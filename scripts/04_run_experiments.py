"""
Step 04 - run every experiment and write the results/ files.

For every dataset x retriever x strategy x provider (invalid combos skipped):
  * nDCG@10, Recall@100, MRR@10
  * LLM latency and search latency (mean / median), measured separately
  * paired t-test against `none` on the SAME queries (p < 0.05 marked)
  * per-query wins / ties / losses against `none`
  * drift check: share of LLM content words that never occur in the corpus
Plus the paper's key analysis (baseline strength vs. gain, Pearson r), the
router evaluation on the held-out 70% split, and claim verdicts.

LLM strategies are evaluated only on queries that have a cached LLM output
(run 03 first). This script NEVER calls an LLM API.

Outputs (results/): main_table.json, per_query.json, router.json,
correlation.json, claims.json, examples.json, literature.json, run_info.json

    python scripts/04_run_experiments.py
"""
import json
import platform
import re
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
from bm25s.stopwords import STOPWORDS_EN_PLUS
from scipy import stats
from tqdm import tqdm

from core.config import (DATASETS, DEV_FRACTION, RESULTS_DIR, RETRIEVERS, SPLIT_SEED, TOP_K)
from core.datasets import doc_text, load_corpus, load_qrels, load_queries, load_split
from core.literature import LITERATURE
from core.metrics import aggregate, per_query
from core.providers import PROVIDERS, LLMCache
from core.reformulate.prompts import TASK_FOR_STRATEGY
from core.reformulate.router import LATENCY_BUDGET_MS, load_labels, route
from core.reformulate.strategies import STRATEGIES, run_strategy, valid_strategies
from core.retrievers import get_retriever

LLM_STRATEGIES = [s for s, c in STRATEGIES.items() if c["llm"]]
ALWAYS_EXPAND = {"sparse": "q2d", "dense": "hyde"}   # "always expand" baseline for the router
MIN_N = 30   # claim verdicts based on LLM runs need at least this many queries (else "pending")
_WORD = re.compile(r"[a-z][a-z\-]{2,}")
STOP = set(STOPWORDS_EN_PLUS)


def run_id(retriever, strategy, provider):
    return f"{retriever}|{strategy}|{provider}"


def mean(xs):
    return float(statistics.fmean(xs)) if xs else 0.0


def median(xs):
    return float(statistics.median(xs)) if xs else 0.0


# ------------------------------------------------------------------ drift check
def corpus_vocabulary(dataset):
    vocab = set()
    for d in load_corpus(dataset).values():
        vocab.update(_WORD.findall(doc_text(d).lower()))
    return vocab


def novel_rate(text, vocab):
    """Share of content words in `text` that never appear anywhere in the corpus."""
    words = [w for w in _WORD.findall(text.lower()) if w not in STOP]
    return sum(w not in vocab for w in words) / len(words) if words else 0.0


# ------------------------------------------------------------------ one dataset
def run_dataset(ds, labels):
    queries, qrels, split = load_queries(ds), load_qrels(ds), load_split(ds)
    all_qids = sorted(q for q in queries if q in qrels)
    vocab = corpus_vocabulary(ds)

    # Which providers have cached outputs for this dataset?
    caches = {p: {t: LLMCache(p, ds, t) for t in ("passage", "rewrite")} for p in PROVIDERS}
    caches = {p: c for p, c in caches.items() if any(len(x) for x in c.values())}

    runs, rows, per_q_out, drift = {}, [], {}, {}
    for p, cs in caches.items():
        drift[p] = {t: mean([novel_rate(e["text"], vocab) for e in c.data.values()])
                    for t, c in cs.items() if len(c)}

    for ret_key, cfg in RETRIEVERS.items():
        retriever = get_retriever(ds, ret_key)
        # ---- build the list of (strategy, provider, qids) to run
        jobs = [(s, "-", all_qids) for s in valid_strategies(cfg["kind"]) if not STRATEGIES[s]["llm"]]
        for p, cs in caches.items():
            for s in LLM_STRATEGIES:
                cache = cs[TASK_FOR_STRATEGY[s]]
                qids = [q for q in all_qids if cache.get(q)]
                if qids:
                    jobs.append((s, p, qids))

        for strategy, p, qids in jobs:
            rid = run_id(ret_key, strategy, p)
            results = {}
            for qid in tqdm(qids, desc=f"{ds} {rid}", leave=False):
                llm_text, llm_ms = None, 0.0
                if p != "-":
                    e = caches[p][TASK_FOR_STRATEGY[strategy]].get(qid)
                    llm_text, llm_ms = e["text"], e["latency_ms"]
                results[qid] = run_strategy(strategy, retriever, queries[qid], llm_text, llm_ms, TOP_K)
            pq = per_query({q: r.hits for q, r in results.items()}, qrels)
            for q, r in results.items():
                pq[q]["llm_ms"] = r.llm_ms
                pq[q]["search_ms"] = r.search_ms
            runs[rid] = pq

        del retriever

    # ---- main table rows (each compared with `none` on the same queries)
    for rid, pq in runs.items():
        ret_key, strategy, p = rid.split("|")
        qids = list(pq)
        base = runs[run_id(ret_key, "none", "-")]
        b = [base[q]["ndcg@10"] for q in qids]
        x = [pq[q]["ndcg@10"] for q in qids]
        agg, base_agg = aggregate(pq), aggregate(base, qids)
        diffs = np.array(x) - np.array(b)
        if strategy == "none" or np.allclose(diffs, 0):
            p_val = None if strategy == "none" else 1.0
        else:
            p_val = float(stats.ttest_rel(x, b).pvalue)
        llm = [pq[q]["llm_ms"] for q in qids]
        srch = [pq[q]["search_ms"] for q in qids]
        task = TASK_FOR_STRATEGY.get(strategy)
        rows.append({
            "dataset": ds, "retriever": ret_key, "strategy": strategy, "provider": p,
            "model": PROVIDERS[p]["model"] if p != "-" else None,
            "n_queries": len(qids),
            "ndcg@10": agg["ndcg@10"], "recall@100": agg["recall@100"], "mrr@10": agg["mrr@10"],
            "base_ndcg@10": base_agg["ndcg@10"], "base_recall@100": base_agg["recall@100"],
            "base_mrr@10": base_agg["mrr@10"],
            "delta_ndcg@10": agg["ndcg@10"] - base_agg["ndcg@10"],
            "p_value": p_val, "significant": p_val is not None and p_val < 0.05,
            "wins": int((diffs > 1e-9).sum()), "ties": int((np.abs(diffs) <= 1e-9).sum()),
            "losses": int((diffs < -1e-9).sum()),
            "llm_ms_mean": mean(llm), "llm_ms_median": median(llm),
            "search_ms_mean": mean(srch), "search_ms_median": median(srch),
            "total_ms_mean": mean(llm) + mean(srch),
            "novel_term_rate": drift.get(p, {}).get(task) if task else None,
        })

    # ---- router on the held-out 70% test split
    router_rows = []
    test_qids = [q for q in split["test"] if q in qrels]
    for ret_key, cfg in RETRIEVERS.items():
        always = ALWAYS_EXPAND[cfg["kind"]]
        for p in ["-"] + list(caches):
            if p == "-":
                qids, llm_entries = test_qids, {}
            else:
                pc = caches[p]["passage"]
                qids = [q for q in test_qids if pc.get(q)]
                llm_entries = {q: pc.get(q) for q in qids}
            if not qids:
                continue
            chosen, log = {}, []
            for q in qids:
                e = llm_entries.get(q)
                d = route(ds, ret_key, queries[q], labels, e["latency_ms"] if e else None, e is not None)
                chosen[q] = d.strategy
                log.append({"qid": q, "planned": d.planned, "chosen": d.strategy})

            def metrics_for(strategy_of):
                vals = {"ndcg@10": [], "recall@100": [], "mrr@10": [], "ms": []}
                for q in qids:
                    s = strategy_of(q)
                    rid = run_id(ret_key, s, p if STRATEGIES[s]["llm"] else "-")
                    r = runs[rid][q]
                    for m in ("ndcg@10", "recall@100", "mrr@10"):
                        vals[m].append(r[m])
                    vals["ms"].append(r["llm_ms"] + r["search_ms"])
                return {m: mean(v) for m, v in vals.items()} | {"per_query": vals["ndcg@10"]}

            never = metrics_for(lambda q: "none")
            routed = metrics_for(lambda q: chosen[q])
            res = {"never": never, "router": routed}
            if p != "-":
                res["always"] = metrics_for(lambda q: always)
            counts = {}
            for s in chosen.values():
                counts[s] = counts.get(s, 0) + 1
            # paired t-test of router / always against never (same queries)
            never_pq = never.pop("per_query")
            for name in ("router", "always"):
                if name in res:
                    pq_vals = res[name].pop("per_query")
                    same = np.allclose(pq_vals, never_pq)
                    res[name]["p_vs_never"] = None if same else float(stats.ttest_rel(pq_vals, never_pq).pvalue)
            router_rows.append({
                "dataset": ds, "retriever": ret_key, "provider": p, "n_queries": len(qids),
                "label": labels[ds][ret_key]["label"], "always_strategy": always,
                "results": res, "chosen_counts": counts, "decisions": log,
            })

    return rows, runs, router_rows, drift


# ------------------------------------------------------------------ analyses
def correlation(rows):
    """The paper's key analysis: baseline strength (x) vs. gain from reformulation (y).

    Points whose run covers fewer than MIN_N queries are too noisy and are left
    out (and counted in `excluded_small_n`).
    """
    pts = [r for r in rows if r["strategy"] != "none"]
    keep = [r for r in pts if r["n_queries"] >= MIN_N]
    out = {"points": [{"dataset": r["dataset"], "retriever": r["retriever"], "strategy": r["strategy"],
                       "provider": r["provider"], "baseline": r["base_ndcg@10"],
                       "gain": r["delta_ndcg@10"], "n": r["n_queries"]} for r in keep],
           "excluded_small_n": len(pts) - len(keep), "min_n": MIN_N}
    llm_pts = [p for p in out["points"] if STRATEGIES[p["strategy"]]["llm"]]
    for name, sel in (("all", out["points"]), ("llm_only", llm_pts)):
        if len(sel) >= 3:
            x = [p["baseline"] for p in sel]
            y = [p["gain"] for p in sel]
            lr = stats.linregress(x, y)
            out[name] = {"n": len(sel), "pearson_r": float(lr.rvalue), "p_value": float(lr.pvalue),
                         "slope": float(lr.slope), "intercept": float(lr.intercept)}
        else:
            out[name] = {"n": len(sel), "pearson_r": None}
    return out


def verdict(ok, partly):
    return "supported" if ok else ("partly" if partly else "not_supported")


def claims(rows, corr, router_rows):
    """Turn results into verdicts for the 5 paper claims. Thresholds are stated in `rule`."""
    all_llm = [r for r in rows if STRATEGIES[r["strategy"]]["llm"]]
    llm_rows = [r for r in all_llm if r["n_queries"] >= MIN_N]
    have = max((r["n_queries"] for r in all_llm), default=0)
    pending = {"verdict": "pending",
               "evidence": (f"Too few LLM outputs so far (max {have} queries per setting; need >= {MIN_N}). "
                            "Run scripts/03, then 04." if all_llm else
                            "No LLM outputs cached yet - run scripts/03, then 04.")}
    out = []

    # 1. helps most when the retriever is weak
    c = corr.get("llm_only", {})
    if c.get("pearson_r") is None or not llm_rows:
        out.append({"id": 1, **pending})
    else:
        r, p = c["pearson_r"], c["p_value"]
        out.append({"id": 1, "verdict": verdict(r < 0 and p < 0.05, r < 0),
                    "evidence": f"Baseline nDCG@10 vs. gain from LLM expansion: r = {r:.2f} "
                                f"(p = {p:.3f}, n = {c['n']}); slope {c['slope']:.2f}.",
                    "rule": "Supported if r < 0 with p < 0.05; partly if r < 0 but not significant."})

    # 2. LLM expansion: big gain for Contriever, moderate for BM25, can hurt strong dense
    def avg_gain(ret):
        g = [r["delta_ndcg@10"] for r in llm_rows if r["retriever"] == ret and r["strategy"] in ("q2d", "hyde")]
        return mean(g) if g else None
    gc, gb, gs = avg_gain("contriever"), avg_gain("bm25"), avg_gain("bge")
    if None in (gc, gb, gs):
        out.append({"id": 2, **pending})
    else:
        any_bge_drop = any(r["delta_ndcg@10"] < 0 for r in llm_rows
                           if r["retriever"] == "bge" and r["strategy"] in ("q2d", "hyde"))
        ok = gc > gb > 0 and gs < gb and any_bge_drop
        partly = gc > gs or any_bge_drop
        out.append({"id": 2, "verdict": verdict(ok, partly),
                    "evidence": f"Mean nDCG@10 change (q2d+HyDE): Contriever {gc*100:+.1f}, "
                                f"BM25 {gb*100:+.1f}, BGE {gs*100:+.1f} points.",
                    "rule": "Supported if Contriever > BM25 > 0, BGE lowest and some BGE run drops; "
                            "partly if only part of that ordering holds."})

    # 3. RM3 still competitive
    ev, ok_any, partly_any = [], False, False
    for ds in DATASETS:
        rm3 = next((r for r in rows if r["dataset"] == ds and r["retriever"] == "bm25" and r["strategy"] == "rm3"), None)
        # each delta is measured against BM25 on its own query set
        best_llm = max((r["delta_ndcg@10"] for r in llm_rows if r["dataset"] == ds and r["retriever"] == "bm25"), default=None)
        if rm3 is None:
            continue
        sig = "*" if rm3["significant"] else ""
        ev.append(f"{DATASETS[ds]['label']}: RM3 {rm3['delta_ndcg@10']*100:+.1f}{sig} vs. BM25"
                  + (f", best BM25+LLM {best_llm*100:+.1f}" if best_llm is not None else ""))
        if rm3["delta_ndcg@10"] >= 0:
            partly_any = True
            if best_llm is not None and rm3["delta_ndcg@10"] >= best_llm - 0.01:
                ok_any = True
    out.append({"id": 3, "verdict": verdict(ok_any, partly_any), "evidence": "; ".join(ev) + ".",
                "rule": "Supported if on some dataset RM3 improves BM25 and is within 1 point of the "
                        "best LLM strategy; partly if it only improves BM25."})

    # 4. latency + drift
    if not llm_rows:
        out.append({"id": 4, **pending})
    else:
        llm_med = median([r["llm_ms_median"] for r in llm_rows])
        # search time of the SAME expanded queries (stable; mixing BM25 ~1 ms with dense ~35 ms was not)
        srch_med = median([r["search_ms_median"] for r in llm_rows])
        drift = [r["novel_term_rate"] for r in llm_rows if r["novel_term_rate"] is not None]
        slow = llm_med >= 10 * max(srch_med, 1e-6)
        drifts = mean(drift) > 0.01 if drift else False
        losses = sum(r["losses"] for r in llm_rows)
        out.append({"id": 4, "verdict": verdict(slow and drifts, slow or drifts),
                    "evidence": f"Median LLM time {llm_med:.0f} ms vs. median search time of the expanded query {srch_med:.1f} ms "
                                f"({llm_med / max(srch_med, 1e-6):.0f}x); {mean(drift)*100:.1f}% of generated "
                                f"content words never occur in the corpus; {losses} per-query losses.",
                    "rule": "Supported if LLM time >= 10x search time AND > 1% of generated words are "
                            "absent from the corpus; partly if only one holds."})

    # 5. our framework (router)
    rr = [r for r in router_rows if r["provider"] != "-" and r["n_queries"] >= MIN_N]
    if not rr:
        max_rn = max((r["n_queries"] for r in router_rows if r["provider"] != "-"), default=0)
        out.append({"id": 5, "verdict": "pending",
                    "evidence": f"Router is evaluated only on held-out test-split queries with LLM outputs: "
                                f"{max_rn} so far, need >= {MIN_N}. Run scripts/03 with --split test, then 04."})
    else:
        better_q = sum(r["results"]["router"]["ndcg@10"] >= max(r["results"]["never"]["ndcg@10"],
                                                                r["results"]["always"]["ndcg@10"]) - 0.005 for r in rr)
        cheaper = sum(r["results"]["router"]["ms"] < r["results"]["always"]["ms"] for r in rr)
        ok = better_q == len(rr) and cheaper == len(rr)
        partly = better_q >= len(rr) / 2
        out.append({"id": 5, "verdict": verdict(ok, partly),
                    "evidence": f"Router within 0.5 points of the best of never/always in {better_q}/{len(rr)} "
                                f"settings and faster than always-expand in {cheaper}/{len(rr)} (70% held-out split).",
                    "rule": "Supported if the router matches the better of never/always (within 0.5 points) "
                            "everywhere while being faster than always-expand; partly if in at least half."})
    return out


def provider_comparison(runs_by_ds):
    """Head-to-head of LLM providers on EXACTLY the queries every provider has.

    For each dataset x retriever x LLM strategy that has outputs from 2+ providers,
    compare nDCG@10 gain over the original query and LLM latency on the shared queries,
    with a paired t-test between providers.
    """
    out = []
    for ds, runs in runs_by_ds.items():
        for rid in runs:
            ret, strat, prov = rid.split("|")
            if prov == "-" or not STRATEGIES[strat]["llm"]:
                continue
            provs = sorted({r.split("|")[2] for r in runs
                            if r.startswith(f"{ret}|{strat}|") and r.split("|")[2] != "-"})
            if len(provs) < 2 or prov != provs[0]:      # handle each group once
                continue
            shared = set.intersection(*(set(runs[f"{ret}|{strat}|{p}"]) for p in provs))
            if not shared:
                continue
            qids = sorted(shared)
            base = runs[run_id(ret, "none", "-")]
            entry = {"dataset": ds, "retriever": ret, "strategy": strat, "n_queries": len(qids),
                     "base_ndcg@10": mean([base[q]["ndcg@10"] for q in qids]), "providers": {}}
            vals = {}
            for p in provs:
                r = runs[f"{ret}|{strat}|{p}"]
                vals[p] = [r[q]["ndcg@10"] for q in qids]
                entry["providers"][p] = {
                    "model": PROVIDERS[p]["model"],
                    "ndcg@10": mean(vals[p]),
                    "delta_ndcg@10": mean(vals[p]) - entry["base_ndcg@10"],
                    "llm_ms_median": median([r[q]["llm_ms"] for q in qids]),
                }
            a, b = (vals[p] for p in provs[:2])
            entry["p_value"] = None if np.allclose(a, b) else float(stats.ttest_rel(a, b).pvalue)
            out.append(entry)
    return out


def pick_examples(runs_by_ds, rows):
    """~10 queries per dataset: biggest wins and losses of expansion (for the Playground)."""
    ex = {}
    for ds, runs in runs_by_ds.items():
        queries = load_queries(ds)
        llm = [r for r in rows if r["dataset"] == ds and STRATEGIES[r["strategy"]]["llm"]]
        cands = llm or [r for r in rows if r["dataset"] == ds and r["strategy"] == "rm3"]
        deltas = []
        for r in cands:
            rid = run_id(r["retriever"], r["strategy"], r["provider"])
            base = runs[run_id(r["retriever"], "none", "-")]
            for q, m in runs[rid].items():
                deltas.append((m["ndcg@10"] - base[q]["ndcg@10"], q, r))
        deltas.sort(key=lambda t: t[0])
        helped = [t for t in reversed(deltas) if t[0] > 0]   # biggest gains first
        hurt = [t for t in deltas if t[0] < 0]               # biggest drops first
        picked, seen = [], set()
        for group in (helped, hurt):
            n = 0
            for d, q, r in group:
                if q in seen or n >= 5:
                    continue
                seen.add(q)
                n += 1
                picked.append({"query_id": q, "text": queries[q], "delta_ndcg@10": d,
                               "retriever": r["retriever"], "strategy": r["strategy"],
                               "provider": r["provider"], "kind": "helped" if d > 0 else "hurt"})
        ex[ds] = picked
    return ex


def main():
    RESULTS_DIR.mkdir(exist_ok=True)
    labels = load_labels()                       # needs results/baselines.json from step 02
    all_rows, all_runs, all_router, drift_all = [], {}, [], {}
    for ds in DATASETS:
        rows, runs, router_rows, drift = run_dataset(ds, labels)
        all_rows += rows
        all_runs[ds] = runs
        all_router += router_rows
        drift_all[ds] = drift

    corr = correlation(all_rows)
    cl = claims(all_rows, corr, all_router)

    def dump(name, obj):
        (RESULTS_DIR / name).write_text(json.dumps(obj, indent=1), encoding="utf-8")

    dump("main_table.json", all_rows)
    dump("per_query.json", all_runs)
    dump("router.json", {"latency_budget_ms": LATENCY_BUDGET_MS, "labels": labels, "rows": all_router})
    dump("correlation.json", corr)
    dump("claims.json", cl)
    dump("examples.json", pick_examples(all_runs, all_rows))
    dump("provider_comparison.json", provider_comparison(all_runs))
    dump("literature.json", LITERATURE)

    # ---- run info: exact models, dates and what was cached
    import torch, sentence_transformers, bm25s
    cache_info = {}
    for p in PROVIDERS:
        for ds in DATASETS:
            for t in ("passage", "rewrite"):
                c = LLMCache(p, ds, t)
                if len(c):
                    stamps = sorted(e["timestamp"] for e in c.data.values())
                    cache_info.setdefault(p, {}).setdefault(ds, {})[t] = {
                        "n": len(c), "models": sorted({e["model"] for e in c.data.values()}),
                        "first_call": stamps[0], "last_call": stamps[-1]}
    dump("run_info.json", {
        "run_date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "datasets": {ds: {"label": DATASETS[ds]["label"], "domain": DATASETS[ds]["domain"],
                          "docs": len(load_corpus(ds)), "test_queries": len(load_queries(ds))}
                     for ds in DATASETS},
        "retrievers": RETRIEVERS,
        "llm_providers": {p: {"label": c["label"], "configured_model": c["model"]} for p, c in PROVIDERS.items()},
        "llm_cache": cache_info,
        "llm_settings": {"temperature": 0, "max_output_tokens": 128},
        "split": {"seed": SPLIT_SEED, "dev_fraction": DEV_FRACTION},
        "router_latency_budget_ms": LATENCY_BUDGET_MS,
        "top_k": TOP_K,
        "environment": {"python": platform.python_version(), "os": platform.platform(),
                        "torch": torch.__version__, "device": "cuda" if torch.cuda.is_available() else "cpu",
                        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
                        "sentence_transformers": sentence_transformers.__version__, "bm25s": bm25s.__version__},
    })

    print(f"\n{len(all_rows)} result rows written to {RESULTS_DIR}")
    for c in cl:
        print(f"  claim {c['id']}: {c['verdict']:<14} {c['evidence']}")


if __name__ == "__main__":
    main()
