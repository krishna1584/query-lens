/**
 * Overview: pitch, a vocabulary-mismatch explainer, headline numbers and the
 * "Paper claim -> Our finding" verdicts (computed in scripts/04, not hardcoded).
 */
import { motion } from "framer-motion";
import { ArrowRight, CheckCircle2, CircleHelp, FileText, TrendingDown, TrendingUp, Timer, XCircle, AlertTriangle } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Badge, Button, Card, SectionTitle, Skeleton } from "@/components/ui";
import { useResults } from "@/hooks/useResults";
import type { Claim, MainRow } from "@/lib/api";
import { DATASET_META, RETRIEVER_META, STRATEGY_META } from "@/lib/strategies";
import { ms, signed } from "@/lib/utils";

export const TEAM = ["Krishna Yadav", "Prateek Balwada", "Vansh Sarna", "Aarnav Kaushal"];
export const PAPER_TITLE =
  "Impact of Query Reformulation Strategies on Information Retrieval Performance in Domain-Specific Question Answering Systems";

const CLAIMS: Record<number, string> = {
  1: "Query reformulation helps most when the base retriever is weak, and helps less (or hurts) when it is already strong.",
  2: "LLM expansion (Query2doc, HyDE) gives large gains for an unsupervised dense retriever, moderate gains for BM25, and can lower scores for strong dense retrievers.",
  3: "Classical pseudo-relevance feedback (RM3) is still competitive on scientific / biomedical collections.",
  4: "LLM reformulation adds latency (seconds instead of milliseconds) and can add drift / hallucinated terms.",
  5: "Our proposed decision framework (Section VI, \"not validated\") chooses sensibly when to reformulate.",
};

const VERDICT = {
  supported: { label: "Supported", icon: CheckCircle2, color: "var(--good)" },
  partly: { label: "Partly", icon: AlertTriangle, color: "var(--warn)" },
  not_supported: { label: "Not supported", icon: XCircle, color: "var(--bad)" },
  pending: { label: "Pending", icon: CircleHelp, color: "var(--muted-foreground)" },
} as const;

/** Animated explainer: the query and the relevant document use different words. */
function VocabMismatch() {
  const pairs = [["heart attack", "myocardial infarction"], ["treatment", "therapy"]];
  const [expanded, setExpanded] = useState(false);
  useEffect(() => { const t = setInterval(() => setExpanded((e) => !e), 3200); return () => clearInterval(t); }, []);
  return (
    <Card className="p-6">
      <div className="mb-4 text-xs font-semibold uppercase tracking-wider text-muted-foreground">The problem: vocabulary mismatch</div>
      <div className="grid items-center gap-4 sm:grid-cols-[1fr_auto_1fr]">
        <div className="rounded-xl bg-muted p-4">
          <div className="text-xs text-muted-foreground">User query</div>
          <div className="mt-1 text-lg font-medium">
            "{pairs[0][0]} {pairs[1][0]}"
            <motion.span initial={false} animate={{ opacity: expanded ? 1 : 0, height: expanded ? "auto" : 0 }}
              className="block overflow-hidden text-base font-normal text-[var(--s-q2d)]">
              + myocardial infarction therapy
            </motion.span>
          </div>
        </div>
        <motion.div animate={{ scale: expanded ? 1.1 : 1 }} className="text-center text-sm">
          {expanded ? <span className="font-medium text-good">match ✓</span> : <span className="text-bad">no shared words ✗</span>}
        </motion.div>
        <div className="rounded-xl border p-4">
          <div className="text-xs text-muted-foreground">Relevant abstract</div>
          <div className="mt-1 text-sm">"Early reperfusion <b>therapy</b> after acute <b>myocardial infarction</b> reduces mortality…"</div>
        </div>
      </div>
      <p className="mt-4 text-sm text-muted-foreground">
        A lexical retriever like BM25 only matches shared words. <b>Query reformulation</b> adds or rewrites terms (with feedback documents or an LLM) so the query speaks the collection's language.
        But it costs time and can add wrong terms. When is it worth it?
      </p>
    </Card>
  );
}

function StatCard({ icon: Icon, label, value, sub, color }: { icon: any; label: string; value: string; sub: string; color: string }) {
  return (
    <motion.div initial={{ opacity: 0, y: 10 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }}>
      <Card className="h-full p-5">
        <div className="flex items-center gap-2 text-sm text-muted-foreground"><Icon className="h-4 w-4" style={{ color }} />{label}</div>
        <div className="mt-2 text-3xl font-semibold tabular-nums tracking-tight">{value}</div>
        <div className="mt-1 text-xs text-muted-foreground">{sub}</div>
      </Card>
    </motion.div>
  );
}

const describe = (r: MainRow) =>
  `${STRATEGY_META[r.strategy]?.label} on ${RETRIEVER_META[r.retriever]?.short}, ${DATASET_META[r.dataset]?.label} (n=${r.n_queries})`;

export default function Overview() {
  const { results, loading } = useResults();
  const rows = (results?.main_table ?? []).filter((r) => r.strategy !== "none");
  const best = rows.length ? rows.reduce((a, b) => (b["delta_ndcg@10"] > a["delta_ndcg@10"] ? b : a)) : null;
  const worst = rows.length ? rows.reduce((a, b) => (b["delta_ndcg@10"] < a["delta_ndcg@10"] ? b : a)) : null;
  const llmRows = rows.filter((r) => STRATEGY_META[r.strategy]?.llm);
  const all = results?.main_table ?? [];
  const median = (xs: number[]) => { const s = [...xs].sort((a, b) => a - b); return s.length ? s[Math.floor(s.length / 2)] : 0; };
  const llmMed = median(llmRows.map((r) => r.llm_ms_median));
  const searchMed = median(all.filter((r) => r.strategy === "none").map((r) => r.search_ms_median));
  const nQueries = Object.values(results?.run_info?.datasets ?? {}).reduce((a: number, d: any) => a + d.test_queries, 0);

  return (
    <div className="space-y-16">
      {/* hero */}
      <section className="grid gap-10 lg:grid-cols-[1.1fr_1fr] lg:items-center">
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
          <Badge className="mb-4 text-primary" color="var(--primary)">B.E. CSE project · Chitkara University</Badge>
          <h1 className="text-4xl font-semibold tracking-tight sm:text-5xl">QueryLens</h1>
          <p className="mt-4 text-lg text-muted-foreground">
            Our paper reviewed the evidence and made claims. <span className="text-foreground">This project builds the system and checks whether those claims hold</span> on real biomedical datasets.
          </p>
          <div className="mt-6 flex items-start gap-3 rounded-xl border bg-card p-4 text-sm">
            <FileText className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
            <div><div className="font-medium">{PAPER_TITLE}</div><div className="mt-1 text-muted-foreground">{TEAM.join(" · ")}</div></div>
          </div>
          <div className="mt-6 flex flex-wrap gap-3">
            <Button asChild><Link to="/playground">Try the playground <ArrowRight className="h-4 w-4" /></Link></Button>
            <Button asChild variant="outline"><Link to="/results">See the results</Link></Button>
          </div>
        </motion.div>
        <VocabMismatch />
      </section>

      {/* headline numbers */}
      <section>
        <SectionTitle eyebrow="From our runs" title="Headline numbers" desc="Computed from results/main_table.json. Gains are nDCG@10 points vs. the original query on the same test queries." />
        {loading ? <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">{[0, 1, 2, 3].map((i) => <Skeleton key={i} className="h-32" />)}</div> : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard icon={TrendingUp} color="var(--good)" label="Best gain" value={best ? signed(best["delta_ndcg@10"]) : "—"} sub={best ? describe(best) : "no runs yet"} />
            <StatCard icon={TrendingDown} color="var(--bad)" label="Worst drop" value={worst ? signed(worst["delta_ndcg@10"]) : "—"} sub={worst ? describe(worst) : "no runs yet"} />
            <StatCard icon={Timer} color="var(--warn)" label="LLM latency cost" value={llmRows.length ? ms(llmMed) : "—"}
              sub={llmRows.length ? `median LLM call vs. ${ms(searchMed)} median search (${Math.round(llmMed / Math.max(searchMed, 0.01))}×)` : `median search ${ms(searchMed)}; LLM outputs not cached yet`} />
            <StatCard icon={FileText} color="var(--primary)" label="Test queries" value={String(nQueries || "—")} sub="SciFact + NFCorpus, official BEIR test splits with expert relevance judgments" />
          </div>
        )}
      </section>

      {/* claims */}
      <section>
        <SectionTitle eyebrow="Paper claim → our finding" title="Do our paper's claims hold?"
          desc="Each verdict is computed by scripts/04_run_experiments.py from our results with a fixed rule (hover a badge to see it). A claim that is not supported is still a valid finding." />
        <div className="space-y-3">
          {[1, 2, 3, 4, 5].map((id, i) => {
            const c: Claim | undefined = results?.claims?.find((x) => x.id === id);
            const v = VERDICT[c?.verdict ?? "pending"];
            return (
              <motion.div key={id} initial={{ opacity: 0, y: 8 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} transition={{ delay: i * 0.05 }}>
                <Card className="grid gap-4 p-5 md:grid-cols-[2fr_auto_2fr] md:items-center">
                  <div><div className="text-xs font-medium text-muted-foreground">Claim {id}</div><div className="mt-1">{CLAIMS[id]}</div></div>
                  <div title={c?.rule} className="flex md:justify-center">
                    <Badge color={v.color} dot={false} className="px-3 py-1 text-sm"><v.icon className="h-4 w-4" />{v.label}</Badge>
                  </div>
                  <div className="text-sm text-muted-foreground">{c?.evidence ?? "Run the experiments to compute this."}</div>
                </Card>
              </motion.div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
