"""
Step 03 - generate (and cache) the LLM outputs needed by q2d / HyDE / rewrite.

Resumable and rate-limit aware:
  * every output is saved to data/llm_cache/{provider}/{dataset}/{task}.json
    immediately, and queries already in the cache are skipped
  * calls are spaced out to respect the provider's requests-per-minute limit
  * when the daily quota runs out the script stops cleanly - just run it
    again tomorrow and it continues where it left off

Queries are processed in a fixed random order (its own seed, independent of
the router's dev/test split, so any subset contains both dev and test
queries). `--limit N` always means "the same N queries", and raising N later
only adds new ones.

Examples
    python scripts/03_generate_llm_cache.py --provider groq
    python scripts/03_generate_llm_cache.py --provider gemini --dataset scifact --limit 60
    python scripts/03_generate_llm_cache.py --provider groq --tasks passage
    python scripts/03_generate_llm_cache.py --provider gemini --dataset scifact --tasks passage --split test --limit 20
    python scripts/03_generate_llm_cache.py --provider groq --tasks passage --match-provider gemini
"""
import argparse
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.config import DATASETS, SPLIT_SEED
from core.datasets import load_queries, load_split
from core.providers import (LLMCache, ProviderUnavailable, QuotaExhausted, cached_generate,
                            get_provider)
from core.reformulate.prompts import TEMPLATES, build_prompt


def ordered_query_ids(dataset: str) -> list[str]:
    ids = sorted(load_queries(dataset))
    random.Random(SPLIT_SEED + 1000).shuffle(ids)  # != split seed
    return ids


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", choices=["gemini", "groq"], required=True)
    ap.add_argument("--dataset", choices=list(DATASETS), help="default: all datasets")
    ap.add_argument("--tasks", nargs="+", choices=list(TEMPLATES), default=list(TEMPLATES))
    ap.add_argument("--limit", type=int, default=None, help="queries per dataset (default: all)")
    ap.add_argument("--split", choices=["dev", "test"], default=None,
                    help="only queries from the router's dev (30%%) or test (70%%) split. "
                         "Useful with a tiny daily quota: 'test' queries also count for the router evaluation")
    ap.add_argument("--match-provider", choices=["gemini", "groq"], default=None,
                    help="only queries that this OTHER provider already has outputs for, so the two "
                         "LLMs can be compared on exactly the same queries")
    args = ap.parse_args()

    provider = get_provider(args.provider)
    if not provider.available:
        sys.exit(f"No API key for {args.provider} in .env - nothing to do.")
    print(f"Provider: {args.provider}  model: {provider.model}  "
          f"(one call every >= {provider.min_interval_s:.1f}s)")

    datasets = [args.dataset] if args.dataset else list(DATASETS)
    new_calls = 0
    try:
        for ds in datasets:
            queries = load_queries(ds)
            qids = ordered_query_ids(ds)
            if args.split:
                keep = set(load_split(ds)[args.split])
                qids = [q for q in qids if q in keep]
            qids = qids[: args.limit]
            for task in args.tasks:
                cache = LLMCache(args.provider, ds, task)
                task_qids = qids
                if args.match_provider:
                    other = LLMCache(args.match_provider, ds, task)
                    task_qids = [q for q in qids if other.get(q)]
                qids_for_task = task_qids
                todo = [q for q in qids_for_task if cache.get(q) is None]
                print(f"[{ds}/{task}] cached {len(qids_for_task) - len(todo)}/{len(qids_for_task)}, to do {len(todo)}")
                for i, qid in enumerate(todo, 1):
                    entry, was_cached = cached_generate(
                        provider, ds, task, qid, build_prompt(task, queries[qid], ds), cache)
                    new_calls += not was_cached
                    if i % 10 == 0 or i == len(todo):
                        print(f"    {i}/{len(todo)}  last: {entry['latency_ms']:.0f} ms")
    except QuotaExhausted as err:
        print(f"\nQuota used up ({err}).\nProgress is saved - run the same command later to continue.")
    except ProviderUnavailable as err:
        print(f"\nProvider problem: {err}\nProgress is saved.")
    print(f"\nNew API calls this run: {new_calls}")


if __name__ == "__main__":
    main()
