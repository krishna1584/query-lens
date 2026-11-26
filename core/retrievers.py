"""
The three retrievers that form our "weak vs. strong" axis:

    bm25        sparse lexical baseline (bm25s, Snowball stemmer, English stopwords)
    contriever  weak dense   - facebook/contriever (unsupervised)
    bge         strong dense - BAAI/bge-small-en-v1.5 (supervised)

Every retriever returns results as a list of (doc_id, score), best first.

Indexes are built once by scripts/02_build_indexes.py and loaded from disk
afterwards (BM25 -> data/indexes/, dense vectors -> data/embeddings/).
"""
from __future__ import annotations

import json
from collections import Counter
from functools import lru_cache

import bm25s
import numpy as np
import Stemmer

from core.config import (DENSE_BATCH_SIZE, DENSE_MAX_SEQ_LEN, EMB_DIR, INDEX_DIR,
                         RETRIEVERS, TOP_K)
from core.datasets import doc_text, load_corpus

_STEMMER = Stemmer.Stemmer("english")


def tokenize(text: str) -> list[str]:
    """Lowercase, drop English stopwords, Snowball-stem. Same for docs and queries."""
    return bm25s.tokenize([text], stopwords="en", stemmer=_STEMMER,
                          return_ids=False, show_progress=False)[0]


def top_k(scores: np.ndarray, doc_ids: list[str], k: int) -> list[tuple[str, float]]:
    """Indices of the k highest scores, sorted best-first, as (doc_id, score)."""
    k = min(k, len(scores))
    idx = np.argpartition(-scores, k - 1)[:k]
    idx = idx[np.argsort(-scores[idx])]
    return [(doc_ids[i], float(scores[i])) for i in idx]


# =====================================================================  BM25
class BM25Retriever:
    name = "bm25"

    def __init__(self, dataset: str):
        self.dataset = dataset
        corpus = load_corpus(dataset)
        self.doc_ids = list(corpus.keys())
        path = INDEX_DIR / dataset / "bm25"
        if path.exists():
            self.model = bm25s.BM25.load(path, show_progress=False)
        else:
            self.model = self.build(dataset, self.doc_ids)
        # Tokenised documents: RM3 needs term counts of the feedback documents.
        self.doc_tokens = {d: tokenize(doc_text(corpus[d])) for d in self.doc_ids}
        self._vocab = self.model.vocab_dict

    @staticmethod
    def build(dataset: str, doc_ids: list[str]) -> bm25s.BM25:
        corpus = load_corpus(dataset)
        texts = [doc_text(corpus[d]) for d in doc_ids]
        tokens = bm25s.tokenize(texts, stopwords="en", stemmer=_STEMMER, show_progress=False)
        model = bm25s.BM25()                            # k1=1.5, b=0.75 (bm25s defaults)
        model.index(tokens, show_progress=False)
        model.save(INDEX_DIR / dataset / "bm25")
        return model

    def _term_scores(self, term: str) -> np.ndarray:
        """BM25 contribution of one (stemmed) term to every document.
        (Deliberately not cached, so measured search times are fair across strategies.)"""
        return self.model.get_scores([term])

    def search_weighted(self, weights: dict[str, float], k: int = TOP_K):
        """Score = sum over terms of weight(term) * BM25(term, doc).

        A plain query uses weight = number of times the term occurs, which is
        exactly how Lucene treats repeated query terms. Query2doc's
        "query x 5 + passage" and RM3's interpolated weights both go through here.
        """
        scores = np.zeros(len(self.doc_ids), dtype=np.float32)
        for term, w in weights.items():
            if term in self._vocab:                     # unseen terms score 0 anyway
                scores += w * self._term_scores(term)
        return top_k(scores, self.doc_ids, k)

    def search(self, text: str, k: int = TOP_K):
        return self.search_weighted(Counter(tokenize(text)), k)


# =====================================================================  Dense
@lru_cache(maxsize=None)
def load_encoder(key: str):
    """Load a sentence-transformers model once per process.

    Uses an NVIDIA GPU if PyTorch can see one (much faster one-off corpus
    encoding), otherwise the CPU. Results are the same either way.
    """
    import torch
    from sentence_transformers import SentenceTransformer   # heavy import, keep lazy
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = SentenceTransformer(RETRIEVERS[key]["model"], device=device)
    model.max_seq_length = DENSE_MAX_SEQ_LEN
    return model


class DenseRetriever:
    def __init__(self, dataset: str, key: str):
        self.dataset, self.name = dataset, key
        self.cfg = RETRIEVERS[key]
        self.encoder = load_encoder(key)
        self.doc_ids, self.doc_vecs = self._load_or_build()

    def _paths(self):
        base = EMB_DIR / self.dataset
        return base / f"{self.name}.npy", base / f"{self.name}.ids.json"

    def _load_or_build(self):
        vec_path, ids_path = self._paths()
        if vec_path.exists() and ids_path.exists():
            return json.loads(ids_path.read_text()), np.load(vec_path)
        corpus = load_corpus(self.dataset)
        doc_ids = list(corpus.keys())
        texts = [self.cfg["passage_prefix"] + doc_text(corpus[d]) for d in doc_ids]
        print(f"  encoding {len(texts)} docs with {self.cfg['model']} (one-off; GPU if available)...")
        vecs = self.encoder.encode(texts, batch_size=DENSE_BATCH_SIZE, show_progress_bar=True,
                                   convert_to_numpy=True,
                                   normalize_embeddings=self.cfg["normalize"]).astype(np.float32)
        vec_path.parent.mkdir(parents=True, exist_ok=True)
        np.save(vec_path, vecs)
        ids_path.write_text(json.dumps(doc_ids))
        return doc_ids, vecs

    def encode_queries(self, texts: list[str]) -> np.ndarray:
        """Embed query-side text (original query, or query + LLM passage)."""
        texts = [self.cfg["query_prefix"] + t for t in texts]
        return self.encoder.encode(texts, batch_size=DENSE_BATCH_SIZE, convert_to_numpy=True,
                                   normalize_embeddings=self.cfg["normalize"])

    def encode_passages(self, texts: list[str]) -> np.ndarray:
        """Embed document-side text (HyDE embeds its fake passages like documents)."""
        texts = [self.cfg["passage_prefix"] + t for t in texts]
        return self.encoder.encode(texts, batch_size=DENSE_BATCH_SIZE, convert_to_numpy=True,
                                   normalize_embeddings=self.cfg["normalize"])

    def search_vector(self, vec: np.ndarray, k: int = TOP_K):
        return top_k(self.doc_vecs @ vec.astype(np.float32), self.doc_ids, k)

    def search(self, text: str, k: int = TOP_K):
        return self.search_vector(self.encode_queries([text])[0], k)

    def search_many(self, texts: list[str], k: int = TOP_K):
        """Batch version of search() - much faster for full experiment runs."""
        vecs = self.encode_queries(texts)
        return [self.search_vector(v, k) for v in vecs]


def get_retriever(dataset: str, key: str):
    """Factory used by scripts and the API."""
    if RETRIEVERS[key]["kind"] == "sparse":
        return BM25Retriever(dataset)
    return DenseRetriever(dataset, key)
