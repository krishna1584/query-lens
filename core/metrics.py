"""
Evaluation helpers built on ir_measures (which wraps the standard trec_eval code).

    nDCG@10    graded relevance, main metric (same as BEIR / our paper's Table III)
    R@100      Recall@100
    RR@10      MRR@10 (reciprocal rank of the first relevant doc in the top 10)

A "run" is {query_id: [(doc_id, score), ...]} - exactly what retrievers return.
"""
from __future__ import annotations

import ir_measures
from ir_measures import RR, R, nDCG

MEASURES = {"ndcg@10": nDCG @ 10, "recall@100": R @ 100, "mrr@10": RR @ 10}


def _to_dicts(run: dict[str, list[tuple[str, float]]]):
    return {qid: {did: float(s) for did, s in hits} for qid, hits in run.items()}


def per_query(run, qrels) -> dict[str, dict[str, float]]:
    """{query_id: {"ndcg@10": x, "recall@100": y, "mrr@10": z}} for every judged query.

    Queries that retrieved nothing get 0 (ir_measures would silently skip them).
    """
    names = {str(m): key for key, m in MEASURES.items()}
    qids = [q for q in run if q in qrels]
    out = {q: {k: 0.0 for k in MEASURES} for q in qids}
    for m in ir_measures.iter_calc(list(MEASURES.values()), qrels, _to_dicts(run)):
        if m.query_id in out:
            out[m.query_id][names[str(m.measure)]] = m.value
    return out


def aggregate(per_q: dict[str, dict[str, float]], qids=None) -> dict[str, float]:
    """Mean of each metric over the given query ids (default: all)."""
    qids = list(per_q) if qids is None else [q for q in qids if q in per_q]
    return {k: sum(per_q[q][k] for q in qids) / len(qids) for k in MEASURES}
