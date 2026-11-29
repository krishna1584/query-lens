/**
 * Results dashboard. Everything here is read from results/*.json
 * (via /api/results). Nothing is hardcoded.
 */
import { Info } from "lucide-react";
import { useMemo, useState } from "react";
import {
  Bar, BarChart, CartesianGrid, ComposedChart, Legend, Line, ReferenceLine, ResponsiveContainer,
  Scatter, Tooltip, XAxis, YAxis,
} from "recharts";
import { Badge, Card, CardContent, CardDescription, CardHeader, CardTitle, Chip, SectionTitle, Skeleton } from "@/components/ui";
import { useResults } from "@/hooks/useResults";
import type { MainRow } from "@/lib/api";
import { DATASET_META, PROVIDER_META, RETRIEVER_META, STRATEGY_META, strategyColor } from "@/lib/strategies";
import { cn, ms, pct, signed } from "@/lib/utils";

const STRAT_ORDER = ["none", "rm3", "q2d", "hyde", "rewrite"];
const RET_ORDER = ["bm25", "contriever", "bge"];

function Empty({ children }: { children: React.ReactNode }) {
  return <div className="rounded-xl border border-dashed p-8 text-center text-sm text-muted-foreground">{children}</div>;
}

function ChartTooltip({ active, payload }: any) {
  if (!active || !payload?.length) return null;
  const d = payload[0].payload;
  return (
    <div className="rounded-xl border bg-card px-3 py-2 text-xs shadow-lg">
      {d.title && <div className="mb-1 font-medium">{d.title}</div>}
      {d.lines?.map((l: string, i: number) => <div key={i} className="text-muted-foreground">{l}</div>)}
    </div>
  );
}

/** Legend row for strategies (identity never by colour alone: names always shown). */
function StrategyLegend({ keys }: { keys: string[] }) {
  return (
    <div className="flex flex-wrap gap-3 text-xs text-muted-foreground">
      {keys.map((k) => (
        <span key={k} className="flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: strategyColor(k) }} />{STRATEGY_META[k]?.label}
        </span>
      ))}
    </div>
  );
}

// ------------------------------------------------------------------ main table
function MainTable({ rows }: { rows: MainRow[] }) {
  const best = useMemo(() => {
    const b: Record<string, number> = {};
    for (const k of ["ndcg@10", "recall@100", "mrr@10"] as const) b[k] = Math.max(...rows.map((r) => r[k]));
    b.delta = Math.max(...rows.filter((r) => r.strategy !== "none").map((r) => r["delta_ndcg@10"]));
    return b;
  }, [rows]);
  const th = "px-3 py-2 text-left text-xs font-medium text-muted-foreground whitespace-nowrap";
  const td = "px-3 py-2 whitespace-nowrap tabular-nums";
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead className="border-b"><tr>
          <th className={th}>Dataset</th><th className={th}>Retriever</th><th className={th}>Strategy</th><th className={th}>LLM</th>
          <th className={cn(th, "text-right")}>n</th><th className={cn(th, "text-right")}>nDCG@10</th>
          <th className={cn(th, "text-right")}>Δ vs original</th><th className={cn(th, "text-right")}>R@100</th>
          <th className={cn(th, "text-right")}>MRR@10</th><th className={cn(th, "text-right")}>W / T / L</th>
          <th className={cn(th, "text-right")}>LLM (median)</th><th className={cn(th, "text-right")}>Search (median)</th>
        </tr></thead>
        <tbody className="divide-y">
          {rows.map((r, i) => (
            <tr key={i} className="hover:bg-muted/50">
              <td className={td}>{DATASET_META[r.dataset]?.label}</td>
              <td className={td}>{RETRIEVER_META[r.retriever]?.short}</td>
              <td className={td}><Badge color={strategyColor(r.strategy)}>{STRATEGY_META[r.strategy]?.label}</Badge></td>
              <td className={cn(td, "text-muted-foreground")}>{PROVIDER_META[r.provider]?.label}</td>
              <td className={cn(td, "text-right text-muted-foreground")}>{r.n_queries}</td>
              <td className={cn(td, "text-right", r["ndcg@10"] === best["ndcg@10"] && "font-bold")}>
                {pct(r["ndcg@10"])}{r.significant && <sup className="text-primary" title={`p = ${r.p_value?.toExponential(1)}`}>*</sup>}
              </td>
              <td className={cn(td, "text-right", r.strategy !== "none" && (r["delta_ndcg@10"] >= 0 ? "text-good" : "text-bad"),
                r.strategy !== "none" && r["delta_ndcg@10"] === best.delta && "font-bold")}>
                {r.strategy === "none" ? "—" : signed(r["delta_ndcg@10"])}
              </td>
              <td className={cn(td, "text-right", r["recall@100"] === best["recall@100"] && "font-bold")}>{pct(r["recall@100"])}</td>
              <td className={cn(td, "text-right", r["mrr@10"] === best["mrr@10"] && "font-bold")}>{pct(r["mrr@10"])}</td>
              <td className={cn(td, "text-right text-muted-foreground")}>{r.strategy === "none" ? "—" : `${r.wins} / ${r.ties} / ${r.losses}`}</td>
              <td className={cn(td, "text-right")}>{r.llm_ms_median ? ms(r.llm_ms_median) : "—"}</td>
              <td className={cn(td, "text-right")}>{ms(r.search_ms_median)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// ------------------------------------------------------------------ page
export default function Dashboard() {
  const { results, loading } = useResults();
  const [dataset, setDataset] = useState<string>("all");
  const [retriever, setRetriever] = useState<string>("all");
  const [metricMode, setMetricMode] = useState<"abs" | "delta">("delta");

  const rows = results?.main_table ?? [];
  const providers = useMemo(() => Array.from(new Set(rows.map((r) => r.provider).filter((p) => p !== "-"))), [rows]);
  const [provider, setProvider] = useState<string>("");
  const prov = provider || providers[0] || "-";

  const filtered = rows.filter((r) => (dataset === "all" || r.dataset === dataset) && (retriever === "all" || r.retriever === retriever));
  const hasLLM = providers.length > 0;

  // grouped bars: one group per retriever, one bar per strategy (selected provider)
  const barDatasets = dataset === "all" ? Object.keys(DATASET_META) : [dataset];
  const barData = (ds: string) => RET_ORDER.map((ret) => {
    const o: any = { retriever: RETRIEVER_META[ret].short };
    for (const s of STRAT_ORDER) {
      const r = rows.find((x) => x.dataset === ds && x.retriever === ret && x.strategy === s && (x.provider === prov || x.provider === "-"));
      if (r) o[s] = +(100 * (metricMode === "abs" ? r["ndcg@10"] : r["delta_ndcg@10"])).toFixed(2);
    }
    return o;
  });
  const barKeys = STRAT_ORDER.filter((s) => rows.some((r) => r.strategy === s && (r.provider === prov || r.provider === "-")))
    .filter((s) => metricMode === "abs" || s !== "none");

  // scatter: baseline vs gain
  const corr = results?.correlation;
  const pts = (corr?.points ?? []).map((p) => ({
    x: +(p.baseline * 100).toFixed(2), y: +(p.gain * 100).toFixed(2), strategy: p.strategy,
    title: `${RETRIEVER_META[p.retriever]?.short} · ${STRATEGY_META[p.strategy]?.label} · ${DATASET_META[p.dataset]?.label}`,
    lines: [`baseline ${(p.baseline * 100).toFixed(1)}`, `gain ${signed(p.gain)}`, p.provider !== "-" ? `LLM: ${PROVIDER_META[p.provider]?.label}` : "no LLM"],
  }));
  const stat = corr?.llm_only?.pearson_r != null ? corr.llm_only : corr?.all;
  const xs = pts.map((p) => p.x);
  const trend = stat?.pearson_r != null && stat.slope != null && xs.length
    ? [Math.min(...xs), Math.max(...xs)].map((x) => ({ x, trend: +(stat.slope! * x + stat.intercept! * 100).toFixed(2) }))
    : [];

  // latency vs quality
  const lat = rows.filter((r) => r.strategy !== "none").map((r) => ({
    x: Math.max(r.total_ms_mean, 0.1), y: +(r["delta_ndcg@10"] * 100).toFixed(2), strategy: r.strategy,
    title: `${RETRIEVER_META[r.retriever]?.short} · ${STRATEGY_META[r.strategy]?.label} · ${DATASET_META[r.dataset]?.label}`,
    lines: [`total ${ms(r.total_ms_mean)} per query`, `Δ nDCG@10 ${signed(r["delta_ndcg@10"])}`],
  }));

  // win / tie / loss
  const wtl = filtered.filter((r) => r.strategy !== "none").map((r) => ({
    name: `${DATASET_META[r.dataset].label} · ${RETRIEVER_META[r.retriever].short} · ${STRATEGY_META[r.strategy].short}${r.provider !== "-" ? ` (${PROVIDER_META[r.provider].label})` : ""}`,
    wins: r.wins, ties: r.ties, losses: r.losses,
  }));

  // Gemini vs Groq: head-to-head on exactly the queries both have (results/provider_comparison.json)
  const pairs = (results?.provider_comparison ?? []).filter((e) => e.providers.gemini && e.providers.groq);

  if (loading) return <div className="space-y-4"><Skeleton className="h-10 w-64" /><Skeleton className="h-96 w-full" /></div>;
  if (!rows.length) return <Empty>No results yet. Run <code>scripts/04_run_experiments.py</code>, then reload.</Empty>;

  return (
    <div className="space-y-8">
      <SectionTitle eyebrow="Experiments" title="Results dashboard"
        desc={<>All numbers from our runs (<code>results/main_table.json</code>). Metrics ×100. <b>*</b> = paired t-test vs. the original query, p &lt; 0.05. Δ is always measured against the original query <i>on the same queries</i>.</>} />

      {!hasLLM && (
        <div className="flex gap-2 rounded-xl border border-warn/40 bg-warn/10 p-4 text-sm">
          <Info className="h-4 w-4 shrink-0 text-warn" />
          No LLM outputs are cached yet, so only the original query and RM3 appear. Run <code>scripts/03_generate_llm_cache.py</code>, then <code>04</code>.
        </div>
      )}

      {/* filters: one row above the charts */}
      <div className="flex flex-wrap items-center gap-2">
        {["all", ...Object.keys(DATASET_META)].map((d) => (
          <Chip key={d} active={dataset === d} onClick={() => setDataset(d)}>{d === "all" ? "All datasets" : DATASET_META[d].label}</Chip>
        ))}
        <span className="mx-2 h-6 w-px bg-border" />
        {["all", ...RET_ORDER].map((r) => (
          <Chip key={r} active={retriever === r} onClick={() => setRetriever(r)}>{r === "all" ? "All retrievers" : RETRIEVER_META[r].short}</Chip>
        ))}
        {providers.length > 1 && <>
          <span className="mx-2 h-6 w-px bg-border" />
          {providers.map((p) => <Chip key={p} active={prov === p} onClick={() => setProvider(p)}>{PROVIDER_META[p]?.label}</Chip>)}
        </>}
      </div>

      <Card>
        <CardHeader><CardTitle>Main results</CardTitle>
          <CardDescription>Best value per column in bold. W/T/L = queries where the strategy beat / tied / lost to the original query (nDCG@10).</CardDescription></CardHeader>
        <CardContent><MainTable rows={filtered} /></CardContent>
      </Card>

      {/* hero: baseline strength vs gain */}
      <Card className="border-primary/30">
        <CardHeader>
          <div className="flex flex-wrap items-center gap-2">
            <CardTitle>Key analysis: does expansion help less when the retriever is already strong?</CardTitle>
            {stat?.pearson_r != null && (
              <Badge color={stat.pearson_r < 0 ? "var(--good)" : "var(--bad)"}>
                Pearson r = {stat.pearson_r.toFixed(2)} · p = {stat.p_value?.toFixed(3)} · n = {stat.n}
              </Badge>
            )}
          </div>
          <CardDescription>One point per retriever × dataset × strategy{hasLLM ? " × LLM" : ""}. x = nDCG@10 of the original query, y = gain from reformulation. A negative slope supports our paper's main claim.
            {corr?.llm_only?.pearson_r == null && " (Trend uses all strategies until LLM outputs are available.)"}</CardDescription>
        </CardHeader>
        <CardContent>
          {pts.length < 2 ? <Empty>Not enough points yet.</Empty> : (
            <>
              <div className="h-80">
                <ResponsiveContainer>
                  <ComposedChart margin={{ top: 10, right: 20, bottom: 20, left: 0 }}>
                    <CartesianGrid strokeDasharray="0" vertical={false} />
                    <XAxis type="number" dataKey="x" name="baseline" domain={["dataMin - 3", "dataMax + 3"]} tickFormatter={(v) => v.toFixed(0)}
                      label={{ value: "Baseline nDCG@10 (original query)", position: "insideBottom", offset: -10 }} />
                    <YAxis type="number" dataKey="y" tickFormatter={(v) => `${v > 0 ? "+" : ""}${v}`}
                      label={{ value: "Gain (points)", angle: -90, position: "insideLeft", offset: 15 }} />
                    <ReferenceLine y={0} stroke="var(--muted-foreground)" strokeOpacity={0.6} />
                    <Tooltip content={<ChartTooltip />} cursor={{ strokeDasharray: "3 3" }} />
                    {trend.length > 0 && <Line data={trend} dataKey="trend" stroke="var(--primary)" strokeWidth={2} strokeDasharray="6 4" dot={false} isAnimationActive={false} legendType="none" />}
                    {Array.from(new Set(pts.map((p) => p.strategy))).map((s) => (
                      <Scatter key={s} data={pts.filter((p) => p.strategy === s)} fill={strategyColor(s)} stroke="var(--card)" strokeWidth={2} r={7} />
                    ))}
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
              <StrategyLegend keys={Array.from(new Set(pts.map((p) => p.strategy)))} />
            </>
          )}
        </CardContent>
      </Card>

      <div className="grid gap-8 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between gap-2">
              <CardTitle>nDCG@10 by strategy</CardTitle>
              <div className="flex gap-1">
                <Chip active={metricMode === "delta"} onClick={() => setMetricMode("delta")}>Gain</Chip>
                <Chip active={metricMode === "abs"} onClick={() => setMetricMode("abs")}>Absolute</Chip>
              </div>
            </div>
            <CardDescription>{hasLLM ? `LLM: ${PROVIDER_META[prov]?.label}. ` : ""}Grouped by retriever, weak → strong.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            {barDatasets.map((ds) => (
              <div key={ds}>
                <div className="mb-1 text-xs font-medium text-muted-foreground">{DATASET_META[ds].label}</div>
                <div className="h-56">
                  <ResponsiveContainer>
                    <BarChart data={barData(ds)} barGap={2} margin={{ left: -10, right: 10 }}>
                      <CartesianGrid vertical={false} />
                      <XAxis dataKey="retriever" tickLine={false} />
                      <YAxis tickLine={false} axisLine={false} />
                      {metricMode === "delta" && <ReferenceLine y={0} stroke="var(--muted-foreground)" />}
                      <Tooltip cursor={{ fill: "var(--muted)", opacity: 0.5 }} formatter={(v: any, n: any) => [v, STRATEGY_META[n]?.label ?? n]} />
                      {barKeys.map((s) => <Bar key={s} dataKey={s} fill={strategyColor(s)} radius={[4, 4, 0, 0]} maxBarSize={22} />)}
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            ))}
            <StrategyLegend keys={barKeys} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Latency vs. quality</CardTitle>
            <CardDescription>Average time per query (LLM + search, log scale) against the nDCG@10 gain. Points to the right cost seconds, not milliseconds.</CardDescription></CardHeader>
          <CardContent>
            <div className="h-72">
              <ResponsiveContainer>
                <ComposedChart margin={{ top: 10, right: 20, bottom: 20, left: 0 }}>
                  <CartesianGrid vertical={false} />
                  <XAxis type="number" dataKey="x" scale="log" domain={["auto", "auto"]} tickFormatter={(v) => ms(v)}
                    label={{ value: "Time per query", position: "insideBottom", offset: -10 }} />
                  <YAxis type="number" dataKey="y" tickFormatter={(v) => `${v > 0 ? "+" : ""}${v}`} />
                  <ReferenceLine y={0} stroke="var(--muted-foreground)" strokeOpacity={0.6} />
                  <Tooltip content={<ChartTooltip />} />
                  {Array.from(new Set(lat.map((p) => p.strategy))).map((s) => (
                    <Scatter key={s} data={lat.filter((p) => p.strategy === s)} fill={strategyColor(s)} stroke="var(--card)" strokeWidth={2} r={7} />
                  ))}
                </ComposedChart>
              </ResponsiveContainer>
            </div>
            <StrategyLegend keys={Array.from(new Set(lat.map((p) => p.strategy)))} />
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader><CardTitle>Per-query wins / ties / losses vs. the original query</CardTitle>
          <CardDescription>Averages can hide harm: a strategy with a small average gain can still hurt many individual queries.</CardDescription></CardHeader>
        <CardContent>
          {wtl.length === 0 ? <Empty>No reformulation runs for this filter.</Empty> : (
            <div style={{ height: Math.max(160, wtl.length * 30 + 60) }}>
              <ResponsiveContainer>
                <BarChart data={wtl} layout="vertical" margin={{ left: 10, right: 20 }} barCategoryGap={6}>
                  <CartesianGrid horizontal={false} />
                  <XAxis type="number" />
                  <YAxis type="category" dataKey="name" width={260} tick={{ fontSize: 11 }} />
                  <Tooltip cursor={{ fill: "var(--muted)", opacity: 0.5 }} />
                  <Legend />
                  <Bar dataKey="wins" name="Wins" stackId="a" fill="var(--good)" stroke="var(--card)" strokeWidth={2} />
                  <Bar dataKey="ties" name="Ties" stackId="a" fill="var(--muted-foreground)" fillOpacity={0.35} stroke="var(--card)" strokeWidth={2} />
                  <Bar dataKey="losses" name="Losses" stackId="a" fill="var(--bad)" stroke="var(--card)" strokeWidth={2} radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </CardContent>
      </Card>

      <div className="grid gap-8 lg:grid-cols-2">
        <Card>
          <CardHeader><CardTitle>Our results vs. literature</CardTitle>
            <CardDescription><b>Not directly comparable</b>: {results?.literature?.note}</CardDescription></CardHeader>
          <CardContent>
            <LiteratureTable rows={rows} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Gemini vs. Groq</CardTitle>
            <CardDescription>Same strategy, different LLM, compared on exactly the queries both providers answered. Δ = nDCG@10 gain over the original query; p = paired t-test Gemini vs. Groq.
              {pairs[0] && <> Models: <code>{pairs[0].providers.gemini.model}</code> vs. <code>{pairs[0].providers.groq.model}</code>.</>}</CardDescription></CardHeader>
          <CardContent>
            {pairs.length === 0 ? (
              <Empty>Needs cached outputs from both providers. Currently: {providers.length ? providers.map((p) => PROVIDER_META[p]?.label).join(", ") : "none"}.</Empty>
            ) : (
              <table className="w-full text-sm">
                <thead className="border-b text-xs text-muted-foreground"><tr>
                  <th className="py-2 text-left">Setting</th><th className="text-right">n</th><th className="text-right">Gemini Δ</th><th className="text-right">Groq Δ</th>
                  <th className="text-right">p</th><th className="text-right">Gemini LLM</th><th className="text-right">Groq LLM</th></tr></thead>
                <tbody className="divide-y">
                  {pairs.map((e) => {
                    const g = e.providers.gemini, q = e.providers.groq;
                    return (
                      <tr key={`${e.dataset}${e.retriever}${e.strategy}`}>
                        <td className="py-2">{DATASET_META[e.dataset].label} · {RETRIEVER_META[e.retriever].short} · {STRATEGY_META[e.strategy].short}</td>
                        <td className="text-right tabular-nums text-muted-foreground">{e.n_queries}</td>
                        <td className={cn("text-right tabular-nums", g["delta_ndcg@10"] > q["delta_ndcg@10"] && "font-bold")}>{signed(g["delta_ndcg@10"])}</td>
                        <td className={cn("text-right tabular-nums", q["delta_ndcg@10"] > g["delta_ndcg@10"] && "font-bold")}>{signed(q["delta_ndcg@10"])}</td>
                        <td className="text-right tabular-nums text-muted-foreground">{e.p_value == null ? "—" : e.p_value.toFixed(2)}</td>
                        <td className="text-right tabular-nums">{ms(g.llm_ms_median)}</td>
                        <td className="text-right tabular-nums">{ms(q.llm_ms_median)}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            )}
          </CardContent>
        </Card>
      </div>

      <DriftCard rows={rows} />
    </div>
  );
}

function LiteratureTable({ rows }: { rows: MainRow[] }) {
  const { results } = useResults();
  const lit = results?.literature;
  // our closest equivalents, on ALL test queries for baselines
  const ours = (ret: string, s: string, ds: string) => {
    const r = rows.find((x) => x.dataset === ds && x.retriever === ret && x.strategy === s);
    return r ? pct(r["ndcg@10"]) : "—";
  };
  if (!lit) return null;
  const mapping: Record<string, [string, string] | null> = {
    "Contriever": ["contriever", "none"], "HyDE (Contriever)": ["contriever", "hyde"],
    "BM25": ["bm25", "none"], "BM25 + query2doc": ["bm25", "q2d"],
    "E5-base + KD": ["bge", "none"], "E5-base + KD + query2doc": ["bge", "q2d"],
  };
  return (
    <table className="w-full text-sm">
      <thead className="border-b text-xs text-muted-foreground">
        <tr><th className="py-2 text-left">Reported system</th><th className="text-right">SciFact</th><th className="text-right">NFCorpus</th>
          <th className="pl-4 text-left">Ours (closest)</th><th className="text-right">SciFact</th><th className="text-right">NFCorpus</th></tr>
      </thead>
      <tbody className="divide-y">
        {lit.rows.map((r) => {
          const m = mapping[r.system];
          return (
            <tr key={r.system}>
              <td className="py-2">{r.system}<div className="text-xs text-muted-foreground">{r.source}</div></td>
              <td className="text-right tabular-nums">{r.scifact ?? "—"}</td>
              <td className="text-right tabular-nums">{r.nfcorpus ?? "—"}</td>
              <td className="pl-4 text-muted-foreground">{m ? `${RETRIEVER_META[m[0]].short} + ${STRATEGY_META[m[1]].short}` : "—"}</td>
              <td className="text-right tabular-nums">{m ? ours(m[0], m[1], "scifact") : "—"}</td>
              <td className="text-right tabular-nums">{m ? ours(m[0], m[1], "nfcorpus") : "—"}</td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}

function DriftCard({ rows }: { rows: MainRow[] }) {
  const items = rows.filter((r) => r.novel_term_rate != null && r.retriever === "bm25");
  if (!items.length) return null;
  return (
    <Card>
      <CardHeader><CardTitle>Drift check: generated words that never appear in the corpus</CardTitle>
        <CardDescription>Share of content words in the LLM output that occur nowhere in the collection, a simple proxy for hallucinated or off-domain terms.</CardDescription></CardHeader>
      <CardContent className="flex flex-wrap gap-3">
        {items.map((r, i) => (
          <div key={i} className="rounded-xl border px-4 py-3">
            <div className="text-xs text-muted-foreground">{DATASET_META[r.dataset].label} · {STRATEGY_META[r.strategy].label} · {PROVIDER_META[r.provider].label}</div>
            <div className="text-xl font-semibold tabular-nums">{pct(r.novel_term_rate)}%</div>
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
