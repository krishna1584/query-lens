"""
The Router: our paper's Section VI decision framework, implemented as simple,
explainable rules. Every decision returns human-readable reasons (shown in the UI).

Implemented steps
  Step 1  Baselines: label each retriever weak/strong from its nDCG@10 on the
          held-out DEV split (30% of test queries), compared with BM25.
  Step 2  Weak retriever  -> expand: HyDE for dense, Query2doc for BM25.
  Step 3  Strong retriever -> do not expand (none), except long queries
          (> 15 tokens) may use Query2doc.
  Step 4  Domain grounding: prefer collection-grounded expansion; for BM25,
          RM3 is the cheap fallback when the LLM is unavailable / over budget.
  Step 6  Safeguards: original query always kept, expansion capped at 128
          tokens, every decision logged, latency budget with fallback.
Not implemented (discussed in the report): Step 5 and Step 7.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field

from core.config import RESULTS_DIR, RETRIEVERS

LATENCY_BUDGET_MS = 2500
LONG_QUERY_TOKENS = 15


@dataclass
class RouterDecision:
    strategy: str                       # the strategy the router picked
    planned: str                        # what it wanted before safeguards
    label: str                          # "weak" | "strong" | "lexical"
    reasons: list[str] = field(default_factory=list)
    steps: list[dict] = field(default_factory=list)   # [{step, title, outcome}] for the UI path


def load_labels() -> dict:
    """Step 1: weak/strong labels per dataset x retriever, from DEV-split baselines."""
    path = RESULTS_DIR / "baselines.json"
    base = json.loads(path.read_text())
    labels = {}
    for ds, by_ret in base.items():
        bm25_dev = by_ret["bm25"]["dev"]["ndcg@10"]
        labels[ds] = {}
        for key, r in by_ret.items():
            dev = r["dev"]["ndcg@10"]
            if RETRIEVERS[key]["kind"] == "sparse":
                lab = "lexical"
            else:
                lab = "weak" if dev < bm25_dev else "strong"
            labels[ds][key] = {"label": lab, "dev_ndcg": dev, "bm25_dev_ndcg": bm25_dev}
    return labels


def route(dataset: str, retriever: str, query: str, labels: dict,
          llm_ms: float | None, llm_ok: bool,
          budget_ms: float = LATENCY_BUDGET_MS) -> RouterDecision:
    """Decide a strategy for one query.

    llm_ok  - an LLM output exists / the call succeeded
    llm_ms  - how long the LLM call took (cached value for dataset queries)
    """
    info = labels[dataset][retriever]
    lab = info["label"]
    sparse = RETRIEVERS[retriever]["kind"] == "sparse"
    n_tokens = len(query.split())
    reasons, steps = [], []

    # ---- Step 1
    if sparse:
        r1 = (f"BM25 is the lexical reference (dev nDCG@10 {info['dev_ndcg']*100:.1f}); "
              f"lexical matching suffers from vocabulary mismatch")
    else:
        cmp = "<" if lab == "weak" else ">="
        r1 = (f"{retriever} dev nDCG@10 {info['dev_ndcg']*100:.1f} {cmp} BM25 "
              f"{info['bm25_dev_ndcg']*100:.1f} -> {lab}")
    reasons.append("Step 1: " + r1)
    steps.append({"step": 1, "title": "Baseline strength", "outcome": lab})

    # ---- Steps 2/3: plan
    if lab in ("weak", "lexical"):
        planned = "q2d" if sparse else "hyde"
        reasons.append(f"Step 2: weak/lexical retriever -> expand with "
                       f"{'Query2doc' if sparse else 'HyDE'}")
        steps.append({"step": 2, "title": "Weak retriever: expand", "outcome": planned})
    else:
        if n_tokens > LONG_QUERY_TOKENS:
            planned = "q2d"
            reasons.append(f"Step 3: strong retriever, but query is long ({n_tokens} > "
                           f"{LONG_QUERY_TOKENS} tokens) -> Query2doc allowed")
        else:
            planned = "none"
            reasons.append(f"Step 3: strong retriever, short query ({n_tokens} tokens) "
                           f"-> keep original query")
        steps.append({"step": 3, "title": "Strong retriever: avoid expansion", "outcome": planned})

    # ---- Step 4 + Step 6: grounding, safeguards, latency budget
    strategy = planned
    if planned != "none":
        problem = None
        if not llm_ok:
            problem = "LLM unavailable"
        elif llm_ms is not None and llm_ms > budget_ms:
            problem = f"LLM took {llm_ms/1000:.1f}s > budget {budget_ms/1000:.1f}s"
        if problem:
            strategy = "rm3" if sparse else "none"
            reasons.append(f"Step 4: {problem} -> "
                           + ("collection-grounded RM3 (no LLM)" if sparse else "fall back to original query"))
            steps.append({"step": 4, "title": "Grounding / fallback", "outcome": strategy})
        else:
            steps.append({"step": 4, "title": "Grounding / fallback", "outcome": "LLM within budget"})
    else:
        steps.append({"step": 4, "title": "Grounding / fallback", "outcome": "not needed"})

    reasons.append("Step 6: original query kept; expansion capped at 128 tokens; "
                   f"latency budget {budget_ms/1000:.1f}s; decision logged")
    steps.append({"step": 6, "title": "Safeguards", "outcome": "applied"})
    return RouterDecision(strategy, planned, lab, reasons, steps)
