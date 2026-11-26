"""
Step 02 - build the BM25 index and dense corpus embeddings for every dataset,
then print the baseline (no reformulation) scores of all three retrievers.

Dense encoding runs once on CPU (a few minutes per model); afterwards the
.npy files in data/embeddings/ are reused. Baselines are also written to
results/baselines.json so later steps (and the router) can read them.

    python scripts/02_build_indexes.py
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.config import DATASETS, RESULTS_DIR, RETRIEVERS, TOP_K
from core.datasets import load_qrels, load_queries, load_split
from core.metrics import aggregate, per_query
from core.retrievers import BM25Retriever, DenseRetriever


def run_baseline(retriever, queries: dict[str, str]):
    """Retrieve top-K for every query with the ORIGINAL query text."""
    qids = list(queries)
    t0 = time.perf_counter()
    if isinstance(retriever, BM25Retriever):
        hits = [retriever.search(queries[q], TOP_K) for q in qids]
    else:
        hits = retriever.search_many([queries[q] for q in qids], TOP_K)
    ms_per_query = (time.perf_counter() - t0) * 1000 / len(qids)
    return dict(zip(qids, hits)), ms_per_query


def main():
    results = {}
    for ds in DATASETS:
        queries, qrels, split = load_queries(ds), load_qrels(ds), load_split(ds)
        results[ds] = {}
        for key, cfg in RETRIEVERS.items():
            print(f"[{ds}] {key}: loading / building index")
            retriever = BM25Retriever(ds) if cfg["kind"] == "sparse" else DenseRetriever(ds, key)
            run, ms = run_baseline(retriever, queries)
            pq = per_query(run, qrels)
            results[ds][key] = {
                "all":  aggregate(pq),
                "dev":  aggregate(pq, split["dev"]),     # used by the router (Step 1)
                "test": aggregate(pq, split["test"]),
                "search_ms_per_query": ms,
                "n_queries": len(pq),
            }

    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "baselines.json").write_text(json.dumps(results, indent=2))

    # ---- pretty print
    print("\nBaseline (original query, all test queries)")
    print(f"{'dataset':<10}{'retriever':<12}{'nDCG@10':>9}{'R@100':>9}{'MRR@10':>9}{'ms/q':>8}")
    for ds, by_ret in results.items():
        for key, r in by_ret.items():
            a = r["all"]
            print(f"{ds:<10}{key:<12}{a['ndcg@10']*100:9.1f}{a['recall@100']*100:9.1f}"
                  f"{a['mrr@10']*100:9.1f}{r['search_ms_per_query']:8.1f}")


if __name__ == "__main__":
    main()
