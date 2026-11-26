"""
Step 05 - export results/ JSON into report-ready tables.

    results/main_table.csv     every row of the main table
    results/tables.md          Markdown tables (main results, router, latency,
                               drift, claims, literature) to paste into the report

    python scripts/05_export_tables.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from core.config import DATASETS, RESULTS_DIR, RETRIEVERS
from core.reformulate.strategies import STRATEGIES


def load(name):
    return json.loads((RESULTS_DIR / name).read_text(encoding="utf-8"))


def md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(lines)


def main():
    rows = load("main_table.json")
    df = pd.DataFrame(rows)
    df.to_csv(RESULTS_DIR / "main_table.csv", index=False)

    out = ["# QueryLens - result tables",
           "",
           "All numbers produced by `scripts/04_run_experiments.py`. nDCG@10, Recall@100 and "
           "MRR@10 are x100. `*` = paired t-test vs. the original query, p < 0.05. "
           "`n` = number of test queries (LLM strategies use only queries with a cached LLM output; "
           "Δ is always computed against the original query on the same queries).",
           ""]

    for ds in DATASETS:
        sub = df[df.dataset == ds].copy()
        if sub.empty:
            continue
        t = pd.DataFrame({
            "Retriever": sub.retriever.map(lambda k: RETRIEVERS[k]["label"]),
            "Strategy": sub.strategy.map(lambda s: STRATEGIES[s]["label"]),
            "LLM": sub.provider.replace("-", "—"),
            "n": sub.n_queries,
            "nDCG@10": [f"{v*100:.1f}{'*' if s else ''}" for v, s in zip(sub["ndcg@10"], sub.significant)],
            "Δ nDCG@10": [("—" if st == "none" else f"{d*100:+.1f}") for d, st in zip(sub["delta_ndcg@10"], sub.strategy)],
            "R@100": (sub["recall@100"] * 100).round(1),
            "MRR@10": (sub["mrr@10"] * 100).round(1),
            "W/T/L": [("—" if st == "none" else f"{w}/{t_}/{l}")
                      for w, t_, l, st in zip(sub.wins, sub.ties, sub.losses, sub.strategy)],
            "LLM ms (median)": sub.llm_ms_median.round(0).astype(int),
            "Search ms (median)": sub.search_ms_median.round(1),
        })
        out += [f"## {DATASETS[ds]['label']}", "", md_table(t), ""]

    # ---- drift
    llm = df[df.novel_term_rate.notna()]
    if not llm.empty:
        d = (llm.groupby(["dataset", "provider", "strategy"]).novel_term_rate.first() * 100).round(1)
        out += ["## Drift check: % of generated content words never seen in the corpus", "",
                md_table(d.reset_index().rename(columns={"novel_term_rate": "% novel words"})), ""]

    # ---- router
    router = load("router.json")
    rr = []
    for r in router["rows"]:
        res = r["results"]
        rr.append({"Dataset": DATASETS[r["dataset"]]["label"], "Retriever": r["retriever"],
                   "Label (dev)": r["label"], "LLM": r["provider"].replace("-", "none (fallback)"),
                   "n": r["n_queries"],
                   "Never nDCG": f"{res['never']['ndcg@10']*100:.1f}",
                   "Always nDCG": f"{res['always']['ndcg@10']*100:.1f}" if "always" in res else "—",
                   "Router nDCG": f"{res['router']['ndcg@10']*100:.1f}",
                   "Never ms": f"{res['never']['ms']:.0f}",
                   "Always ms": f"{res['always']['ms']:.0f}" if "always" in res else "—",
                   "Router ms": f"{res['router']['ms']:.0f}",
                   "Router chose": ", ".join(f"{k}:{v}" for k, v in r["chosen_counts"].items())})
    out += [f"## Router (held-out 70% split, latency budget {router['latency_budget_ms']} ms)", "",
            md_table(pd.DataFrame(rr)), ""]

    # ---- correlation + claims
    corr = load("correlation.json")
    out += ["## Baseline strength vs. gain", ""]
    for k in ("llm_only", "all"):
        c = corr.get(k, {})
        if c.get("pearson_r") is not None:
            out.append(f"- **{k}**: Pearson r = {c['pearson_r']:.3f} (p = {c['p_value']:.4f}, n = {c['n']}), "
                       f"slope = {c['slope']:.3f}")
        else:
            out.append(f"- **{k}**: not enough points (n = {c.get('n', 0)})")
    out.append("")
    claims = load("claims.json")
    out += ["## Paper claims → our findings", "",
            md_table(pd.DataFrame([{"Claim": c["id"], "Verdict": c["verdict"], "Evidence": c["evidence"]}
                                   for c in claims])), ""]

    lit = load("literature.json")
    out += ["## Reported in literature (not directly comparable)", "", lit["note"], "",
            md_table(pd.DataFrame(lit["rows"]).astype(object).fillna("—")), ""]

    (RESULTS_DIR / "tables.md").write_text("\n".join(out), encoding="utf-8")
    print(f"Wrote {RESULTS_DIR / 'main_table.csv'} and {RESULTS_DIR / 'tables.md'}")


if __name__ == "__main__":
    main()
