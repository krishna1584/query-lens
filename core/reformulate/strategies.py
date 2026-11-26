"""
Query reformulation strategies.

    none     original query (baseline)
    rm3      classical pseudo-relevance feedback (BM25 only, no LLM)
    q2d      Query2doc  - LLM passage appended to the query
    hyde     HyDE       - LLM "hypothetical document" used for search
    rewrite  LLM rewrites the query into a clear domain search query

`run_strategy()` is the single entry point used by BOTH the experiment script
and the API, so the numbers in the app and in results/ come from the same code.
It returns a `StrategyRun`: the reformulated text, the words that were added
(for highlighting), the ranked hits and the latency split (LLM vs. search).

LLM text is passed in (`llm_text`, `llm_ms`) - callers get it from the cache
(core/providers.py). Strategies themselves never call an API.
"""
from __future__ import annotations

import re
import time
from collections import Counter
from dataclasses import dataclass, field

import numpy as np

from core.config import TOP_K
from core.retrievers import BM25Retriever, DenseRetriever, _STEMMER, tokenize

STRATEGIES = {
    "none":    {"label": "Original query", "llm": False, "sparse_only": False},
    "rm3":     {"label": "RM3 (PRF)",      "llm": False, "sparse_only": True},
    "q2d":     {"label": "Query2doc",      "llm": True,  "sparse_only": False},
    "hyde":    {"label": "HyDE",           "llm": True,  "sparse_only": False},
    "rewrite": {"label": "LLM rewrite",    "llm": True,  "sparse_only": False},
}

# --- parameters from the original papers / our spec
RM3_FB_DOCS = 10          # feedback documents
RM3_FB_TERMS = 10         # expansion terms
RM3_ORIG_WEIGHT = 0.5     # weight of the original query
Q2D_QUERY_REPEAT = 5      # Query2doc sparse: query x 5 + passage
MAX_EXPANSION_TOKENS = 128

_WORD = re.compile(r"[A-Za-z][A-Za-z\-]+")


@dataclass
class StrategyRun:
    strategy: str
    query: str
    text: str                       # what was actually searched (for display)
    added_terms: list[str]          # words not in the original query (highlighting)
    hits: list[tuple[str, float]]   # (doc_id, score), best first
    llm_ms: float = 0.0
    search_ms: float = 0.0
    notes: list[str] = field(default_factory=list)


def cap_tokens(text: str, n: int = MAX_EXPANSION_TOKENS) -> str:
    """Safeguard: keep at most n whitespace tokens of LLM text."""
    words = text.split()
    return text if len(words) <= n else " ".join(words[:n])


def added_words(original: str, new_text: str) -> list[str]:
    """Distinct words in new_text whose stem does not occur in the original query."""
    orig_stems = set(tokenize(original))
    seen, out = set(), []
    for w in _WORD.findall(new_text):
        stems = tokenize(w)
        if stems and stems[0] not in orig_stems and w.lower() not in seen:
            seen.add(w.lower())
            out.append(w)
    return out


# ===================================================================== RM3
def rm3_weights(bm25: BM25Retriever, query: str):
    """RM3: interpolate the original query with a relevance model built from
    the top-k feedback documents.

        P(t|R) ~ sum_d  P(t|d) * P(q|d)      P(t|d) = tf / |d|
                                             P(q|d) = normalised BM25 score
        final  = 0.5 * P(t|q) + 0.5 * P(t|R) (top-10 terms, each part sums to 1)
    """
    q_counts = Counter(tokenize(query))
    fb = bm25.search_weighted(q_counts, RM3_FB_DOCS)
    total = sum(s for _, s in fb) or 1.0
    rel: Counter = Counter()
    for doc_id, score in fb:
        toks = bm25.doc_tokens[doc_id]
        if not toks:
            continue
        for t, tf in Counter(toks).items():
            rel[t] += (tf / len(toks)) * (score / total)
    expansion = dict(rel.most_common(RM3_FB_TERMS))
    exp_sum = sum(expansion.values()) or 1.0
    q_sum = sum(q_counts.values()) or 1.0

    weights: Counter = Counter()
    for t, c in q_counts.items():
        weights[t] += RM3_ORIG_WEIGHT * c / q_sum
    for t, w in expansion.items():
        weights[t] += (1 - RM3_ORIG_WEIGHT) * w / exp_sum
    return weights, list(expansion), [d for d, _ in fb]


def _surface_forms(bm25: BM25Retriever, doc_ids: list[str], stems: list[str]) -> dict[str, str]:
    """Map stems (e.g. 'diabet') back to a readable word from the feedback docs."""
    from core.datasets import doc_text, load_corpus
    corpus = load_corpus(bm25.dataset)
    want, found = set(stems), {}
    for d in doc_ids:
        for w in _WORD.findall(doc_text(corpus[d])):
            s = _STEMMER.stemWord(w.lower())
            if s in want and s not in found:
                found[s] = w.lower()
    return found


# ===================================================================== main entry
def run_strategy(strategy: str, retriever, query: str, llm_text: str | None = None,
                 llm_ms: float = 0.0, k: int = TOP_K) -> StrategyRun:
    """Reformulate `query` with `strategy` and search with `retriever`."""
    sparse = isinstance(retriever, BM25Retriever)
    if STRATEGIES[strategy]["sparse_only"] and not sparse:
        raise ValueError(f"{strategy} is BM25-only")
    if STRATEGIES[strategy]["llm"]:
        if not llm_text:
            raise ValueError(f"{strategy} needs LLM output")
        llm_text = cap_tokens(llm_text)

    t0 = time.perf_counter()
    notes: list[str] = []

    if strategy == "none":
        text, added = query, []
        hits = retriever.search(query, k)

    elif strategy == "rm3":
        weights, exp_stems, fb_docs = rm3_weights(retriever, query)
        hits = retriever.search_weighted(weights, k)
        orig = set(tokenize(query))
        new = [s for s in exp_stems if s not in orig]
        forms = _surface_forms(retriever, fb_docs, new)
        added = [forms.get(s, s) for s in new]
        text = query + " " + " ".join(added)
        notes.append(f"{RM3_FB_TERMS} terms from top-{RM3_FB_DOCS} BM25 docs, original weight {RM3_ORIG_WEIGHT}")

    elif strategy == "q2d":
        added = added_words(query, llm_text)
        if sparse:
            # Query2doc (Wang et al., 2023): repeat the query 5x so the passage cannot drown it
            weights = Counter(tokenize(query))
            for t in weights:
                weights[t] *= Q2D_QUERY_REPEAT
            weights.update(tokenize(llm_text))
            hits = retriever.search_weighted(weights, k)
            text = f"({query}) x{Q2D_QUERY_REPEAT} + {llm_text}"
        else:
            text = f"{query} {llm_text}"
            hits = retriever.search(text, k)

    elif strategy == "hyde":
        added = added_words(query, llm_text)
        if sparse:
            text = llm_text                        # HyDE searches with the fake document
            hits = retriever.search(llm_text, k)
        else:
            # HyDE (Gao et al., 2023): average the query and hypothetical-doc vectors
            q_vec = retriever.encode_queries([query])[0]
            d_vec = retriever.encode_passages([llm_text])[0]
            vec = np.mean([q_vec, d_vec], axis=0)
            if retriever.cfg["normalize"]:
                vec = vec / (np.linalg.norm(vec) or 1.0)
            hits = retriever.search_vector(vec, k)
            text = llm_text
            notes.append("vector = mean(query, hypothetical document)")

    elif strategy == "rewrite":
        text = llm_text.splitlines()[0].strip().strip('"') if llm_text.strip() else query
        added = added_words(query, text)
        hits = retriever.search(text, k)

    else:
        raise ValueError(f"unknown strategy {strategy}")

    search_ms = (time.perf_counter() - t0) * 1000
    return StrategyRun(strategy, query, text, added, hits, llm_ms if STRATEGIES[strategy]["llm"] else 0.0,
                       search_ms, notes)


def valid_strategies(retriever_kind: str) -> list[str]:
    return [s for s, c in STRATEGIES.items() if not (c["sparse_only"] and retriever_kind != "sparse")]
