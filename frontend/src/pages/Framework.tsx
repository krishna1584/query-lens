/**
 * Framework: our paper's Section VI as an interactive vertical flowchart,
 * with the router-vs-always-vs-never results (results/router.json) below.
 */
import { AnimatePresence, motion } from "framer-motion";
import { ChevronDown } from "lucide-react";
import { useState } from "react";
import { Badge, Card, CardContent, CardDescription, CardHeader, CardTitle, SectionTitle } from "@/components/ui";
import { useResults } from "@/hooks/useResults";
import { DATASET_META, PROVIDER_META, RETRIEVER_META, STRATEGY_META, strategyColor } from "@/lib/strategies";
import { cn, ms, pct } from "@/lib/utils";

const STEPS = [
  { n: 1, title: "Baselines", paper: "Measure BM25 and a dense retriever with nDCG@10 and recall on a judged test set.",
    impl: "Baseline nDCG@10 for each retriever on a held-out dev split (30% of test queries, seed 42). Dense retrievers below BM25 are labelled weak, the others strong. Router results are reported only on the other 70%.", status: "implemented" },
  { n: 2, title: "Weak retriever", paper: "If baselines are poor, try cheap PRF such as RM3, then LLM expansion; for an unsupervised dense retriever test HyDE.",
    impl: "Weak dense retriever → HyDE. BM25 (lexical) → Query2doc.", status: "implemented" },
  { n: 3, title: "Strong retriever", paper: "Do not expand by default; test expansion only where likely to help, e.g. long queries.",
    impl: "Strong retriever → original query. Exception: queries longer than 15 tokens may use Query2doc.", status: "implemented" },
  { n: 4, title: "Domain grounding", paper: "Map terms to an ontology (UMLS / MeSH) and prefer expansions based on text from the collection.",
    impl: "Collection-grounded expansion preferred: for BM25, RM3 (built from top-ranked collection documents) is used when the LLM is unavailable or over budget. Ontology mapping not implemented.", status: "partial" },
  { n: 5, title: "Query type", paper: "Use decomposition for multi-hop questions and conversational rewriting for follow-ups.",
    impl: "Not implemented. Our test queries are single-turn claims and questions.", status: "future" },
  { n: 6, title: "Safeguards", paper: "Keep the original query, limit expansion length, log every reformulation, set a latency budget.",
    impl: "Original query always kept; LLM text capped at 128 tokens; every decision logged with reasons; 2.5 s latency budget with fallback.", status: "implemented" },
  { n: 7, title: "Evaluation", paper: "Measure end-to-end answer quality and user outcomes, not only retrieval scores.",
    impl: "Future work: we measure retrieval quality (nDCG@10, Recall@100, MRR@10) and latency only.", status: "future" },
];

const STATUS = {
  implemented: { label: "Implemented", color: "var(--good)" },
  partial: { label: "Partly implemented", color: "var(--warn)" },
  future: { label: "Future work", color: "var(--muted-foreground)" },
} as const;

export default function Framework() {
  const { results } = useResults();
  const [open, setOpen] = useState<number | null>(1);
  const router = results?.router;
  const rows = router?.rows ?? [];
  const withLLM = rows.filter((r) => r.provider !== "-");
  const shown = withLLM.length ? withLLM : rows;

  return (
    <div className="space-y-12">
      <SectionTitle eyebrow="Section VI of our paper" title="The decision framework, implemented as a router"
        desc="The paper proposed these steps but said they were not validated. Steps 1–4 and 6 are implemented as a rule-based router whose every decision comes with readable reasons. Click a step." />

      <div className="mx-auto max-w-3xl">
        {STEPS.map((s, i) => {
          const st = STATUS[s.status as keyof typeof STATUS];
          const isOpen = open === s.n;
          const future = s.status === "future";
          return (
            <div key={s.n} className="relative pl-14">
              {i < STEPS.length - 1 && <div className="absolute left-[19px] top-10 h-full w-0.5 bg-border" />}
              <div className={cn("absolute left-0 top-2 grid h-10 w-10 place-items-center rounded-full border-2 text-sm font-semibold",
                future ? "border-dashed bg-background text-muted-foreground" : "border-primary bg-primary text-primary-foreground")}>{s.n}</div>
              <motion.div layout className="pb-6">
                <button onClick={() => setOpen(isOpen ? null : s.n)}
                  className={cn("w-full rounded-2xl border bg-card p-4 text-left transition-shadow hover:shadow-md", future && "opacity-70", isOpen && "ring-2 ring-ring/40")}>
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold">Step {s.n}: {s.title}</span>
                      <Badge color={st.color}>{st.label}</Badge>
                    </div>
                    <ChevronDown className={cn("h-4 w-4 text-muted-foreground transition-transform", isOpen && "rotate-180")} />
                  </div>
                  <AnimatePresence initial={false}>
                    {isOpen && (
                      <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} className="overflow-hidden">
                        <div className="mt-3 grid gap-3 text-sm sm:grid-cols-2">
                          <div className="rounded-lg bg-muted p-3"><div className="mb-1 text-xs font-medium text-muted-foreground">Paper says</div>{s.paper}</div>
                          <div className="rounded-lg border p-3"><div className="mb-1 text-xs font-medium text-muted-foreground">Our router does</div>{s.impl}</div>
                        </div>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </button>
              </motion.div>
            </div>
          );
        })}
      </div>

      {/* Step 1 labels */}
      {router && (
        <Card>
          <CardHeader><CardTitle>Step 1 output: weak / strong labels (dev split)</CardTitle>
            <CardDescription>nDCG@10 on the 30% dev split. Dense retrievers below BM25 are weak.</CardDescription></CardHeader>
          <CardContent className="grid gap-3 sm:grid-cols-2">
            {Object.entries(router.labels).map(([ds, byRet]) => (
              <div key={ds} className="rounded-xl border p-4">
                <div className="mb-2 text-sm font-medium">{DATASET_META[ds]?.label}</div>
                {Object.entries(byRet).map(([ret, l]) => (
                  <div key={ret} className="flex items-center justify-between py-1 text-sm">
                    <span>{RETRIEVER_META[ret]?.label}</span>
                    <span className="flex items-center gap-2 tabular-nums">{pct(l.dev_ndcg)}
                      <Badge color={l.label === "strong" ? "var(--good)" : l.label === "weak" ? "var(--bad)" : "var(--primary)"}>{l.label}</Badge></span>
                  </div>
                ))}
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader><CardTitle>Router vs. never expand vs. always expand</CardTitle>
          <CardDescription>Held-out 70% split. "Always" = the expansion the router would use for that retriever (Query2doc for BM25, HyDE for dense). Time = LLM + search per query. Latency budget {router ? ms(router.latency_budget_ms) : "—"}.
            {!withLLM.length && " No LLM outputs cached yet: shown is the router's no-LLM fallback behaviour (Step 4)."}</CardDescription></CardHeader>
        <CardContent className="overflow-x-auto">
          {shown.length === 0 ? <div className="text-sm text-muted-foreground">Run scripts/04 to evaluate the router.</div> : (
            <table className="w-full text-sm">
              <thead className="border-b text-xs text-muted-foreground"><tr>
                <th className="py-2 text-left">Setting</th><th className="text-right">n</th>
                <th className="text-right">Never</th><th className="text-right">Always</th><th className="text-right">Router</th>
                <th className="text-right">Never time</th><th className="text-right">Always time</th><th className="text-right">Router time</th>
                <th className="pl-4 text-left">Router chose</th></tr></thead>
              <tbody className="divide-y">
                {shown.map((r, i) => {
                  const res = r.results;
                  const vals = [res.never["ndcg@10"], res.always?.["ndcg@10"] ?? -1, res.router["ndcg@10"]];
                  const best = Math.max(...vals);
                  const cell = (v: number | undefined) => v == null ? "—" : <span className={cn(v === best && "font-bold")}>{pct(v)}</span>;
                  return (
                    <tr key={i}>
                      <td className="py-2">{DATASET_META[r.dataset]?.label} · {RETRIEVER_META[r.retriever]?.short}
                        <span className="text-muted-foreground"> ({r.label}{r.provider !== "-" ? `, ${PROVIDER_META[r.provider]?.label}` : ", no LLM"})</span></td>
                      <td className="text-right text-muted-foreground">{r.n_queries}</td>
                      <td className="text-right tabular-nums">{cell(res.never["ndcg@10"])}</td>
                      <td className="text-right tabular-nums">{cell(res.always?.["ndcg@10"])}</td>
                      <td className="text-right tabular-nums">{cell(res.router["ndcg@10"])}</td>
                      <td className="text-right tabular-nums">{ms(res.never.ms)}</td>
                      <td className="text-right tabular-nums">{res.always ? ms(res.always.ms) : "—"}</td>
                      <td className="text-right tabular-nums">{ms(res.router.ms)}</td>
                      <td className="pl-4">
                        <div className="flex flex-wrap gap-1">
                          {Object.entries(r.chosen_counts).map(([s, n]) => <Badge key={s} color={strategyColor(s)}>{STRATEGY_META[s]?.short} {n}</Badge>)}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
