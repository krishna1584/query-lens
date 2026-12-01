/**
 * Playground: run one query through several strategies side by side.
 * Dataset queries use cached LLM outputs (works offline); typed queries
 * call the LLM live once (if a key is configured) and are cached.
 */
import { AnimatePresence, motion } from "framer-motion";
import { AlertTriangle, CheckCircle2, ChevronDown, CircleDashed, Clock, Cpu, Info, Route as RouteIcon, Search, Sparkles } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { Badge, Button, Card, Chip, Select, SectionTitle, Skeleton } from "@/components/ui";
import { useResults } from "@/hooks/useResults";
import { api, type Example, type SearchColumn, type SearchResponse } from "@/lib/api";
import { DATASET_META, PROVIDER_META, RETRIEVER_META, STRATEGY_META, strategyColor } from "@/lib/strategies";
import { cn, ms, pct, signed } from "@/lib/utils";

const ALL_STRATEGIES = ["none", "rm3", "q2d", "hyde", "rewrite", "router"];

/** Highlight words that the reformulation added. */
function Highlighted({ text, added, color }: { text: string; added: string[]; color: string }) {
  const set = new Set(added.map((w) => w.toLowerCase()));
  const parts = text.split(/(\s+|[.,;:()"])/);
  return (
    <span>
      {parts.map((p, i) => set.has(p.toLowerCase())
        ? <mark key={i} className="rounded px-0.5" style={{ backgroundColor: `color-mix(in srgb, ${color} 22%, transparent)`, color: "inherit" }}>{p}</mark>
        : <span key={i}>{p}</span>)}
    </span>
  );
}

function RouterPath({ r }: { r: NonNullable<SearchColumn["router"]> }) {
  return (
    <div className="space-y-2">
      <ol className="relative space-y-2 border-l pl-4">
        {r.steps.map((s) => (
          <li key={s.step} className="relative text-xs">
            <span className="absolute -left-[21px] top-0.5 grid h-3 w-3 place-items-center rounded-full bg-[var(--s-router)]" />
            <span className="font-medium">Step {s.step}: {s.title}</span>
            <span className="text-muted-foreground"> → {s.outcome}</span>
          </li>
        ))}
      </ol>
      <details className="text-xs text-muted-foreground">
        <summary className="cursor-pointer select-none font-medium text-foreground">Why? ({r.reasons.length} reasons)</summary>
        <ul className="mt-1 list-disc space-y-1 pl-4">{r.reasons.map((x, i) => <li key={i}>{x}</li>)}</ul>
      </details>
    </div>
  );
}

function Column({ col, baseline, index }: { col: SearchColumn; baseline?: number; index: number }) {
  const color = strategyColor(col.strategy);
  const eff = col.effective_strategy ?? col.strategy;
  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: index * 0.06 }}>
      <Card className="flex h-full flex-col overflow-hidden">
        <div className="h-1" style={{ backgroundColor: color }} />
        <div className="space-y-3 p-4">
          <div className="flex items-center justify-between gap-2">
            <h3 className="flex items-center gap-2 font-semibold"><span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: color }} />{STRATEGY_META[col.strategy]?.label ?? col.label}</h3>
            {col.metrics && (
              <Badge color={color} title="nDCG@10 for this query">
                nDCG@10 {pct(col.metrics["ndcg@10"])}
                {baseline != null && col.strategy !== "none" && (
                  <span className={cn("ml-1", col.metrics["ndcg@10"] - baseline >= 0 ? "text-good" : "text-bad")}>
                    ({signed(col.metrics["ndcg@10"] - baseline)})
                  </span>
                )}
              </Badge>
            )}
          </div>

          {col.error ? (
            <div className="flex gap-2 rounded-lg bg-warn/10 p-3 text-sm"><AlertTriangle className="h-4 w-4 shrink-0 text-warn" />{col.error}</div>
          ) : (
            <>
              <div className="flex flex-wrap gap-1.5 text-xs">
                <Badge className="text-muted-foreground"><Sparkles className="h-3 w-3" />LLM {col.latency?.llm_ms ? ms(col.latency.llm_ms) : "—"}</Badge>
                <Badge className="text-muted-foreground"><Clock className="h-3 w-3" />search {ms(col.latency?.search_ms)}</Badge>
                {col.llm && <Badge className="text-muted-foreground" title={col.llm.model}><Cpu className="h-3 w-3" />{col.llm.source}</Badge>}
              </div>

              {col.router && (
                <div className="rounded-lg border border-dashed p-3">
                  <div className="mb-2 flex items-center gap-1.5 text-xs font-medium">
                    <RouteIcon className="h-3.5 w-3.5" /> Router chose
                    <Badge color={strategyColor(col.router.chosen)}>{STRATEGY_META[col.router.chosen]?.label}</Badge>
                  </div>
                  <RouterPath r={col.router} />
                </div>
              )}

              <div className="rounded-lg bg-muted/60 p-3 text-sm leading-relaxed">
                <div className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
                  {eff === "none" ? "Query" : "Reformulated query"}
                  {col.added_terms && col.added_terms.length > 0 && <span className="normal-case"> · {col.added_terms.length} new words highlighted</span>}
                </div>
                <div className="max-h-40 overflow-y-auto"><Highlighted text={col.text ?? ""} added={col.added_terms ?? []} color={strategyColor(eff)} /></div>
              </div>
            </>
          )}
        </div>

        {!col.error && (
          <ol className="flex-1 divide-y border-t">
            {col.results?.map((d) => (
              <li key={d.doc_id} className="flex gap-3 px-4 py-3">
                <span className="w-5 shrink-0 pt-0.5 text-right text-xs tabular-nums text-muted-foreground">{d.rank}</span>
                <div className="min-w-0 flex-1">
                  <div className="flex items-start gap-1.5">
                    {d.is_relevant === true && <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-good" aria-label="relevant" />}
                    {d.is_relevant === false && <CircleDashed className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground/40" />}
                    <p className="text-sm font-medium leading-snug">{d.title || d.doc_id}</p>
                  </div>
                  <p className="mt-1 line-clamp-2 text-xs text-muted-foreground">{d.snippet}</p>
                </div>
              </li>
            ))}
          </ol>
        )}
      </Card>
    </motion.div>
  );
}

function ExamplePicker({ examples, onPick }: { examples: Example[]; onPick: (e: Example) => void }) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const close = (e: MouseEvent) => { if (!ref.current?.contains(e.target as Node)) setOpen(false); };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);
  return (
    <div className="relative" ref={ref}>
      <Button variant="outline" onClick={() => setOpen(!open)} type="button">Example queries <ChevronDown className="h-4 w-4" /></Button>
      <AnimatePresence>
        {open && (
          <motion.ul initial={{ opacity: 0, y: -4 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}
            className="absolute right-0 z-30 mt-2 max-h-96 w-[min(36rem,90vw)] overflow-y-auto rounded-xl border bg-card p-1 shadow-lg">
            {examples.map((e) => (
              <li key={e.query_id}>
                <button type="button" onClick={() => { onPick(e); setOpen(false); }}
                  className="w-full rounded-lg px-3 py-2 text-left text-sm hover:bg-muted">
                  <div className="flex items-center gap-2">
                    {e.kind === "helped" && <Badge color="var(--good)">expansion helped {signed(e["delta_ndcg@10"])}</Badge>}
                    {e.kind === "hurt" && <Badge color="var(--bad)">expansion hurt {signed(e["delta_ndcg@10"])}</Badge>}
                    {e.strategy && <span className="text-xs text-muted-foreground">{STRATEGY_META[e.strategy]?.short} · {RETRIEVER_META[e.retriever ?? ""]?.short}</span>}
                  </div>
                  <div className="mt-1">{e.text}</div>
                </button>
              </li>
            ))}
          </motion.ul>
        )}
      </AnimatePresence>
    </div>
  );
}

export default function Playground() {
  const { health } = useResults();
  const [dataset, setDataset] = useState("scifact");
  const [retriever, setRetriever] = useState("bm25");
  const [provider, setProvider] = useState("gemini");
  const [strategies, setStrategies] = useState<string[]>(["none", "rm3", "q2d", "router"]);
  const [query, setQuery] = useState("");
  const [queryId, setQueryId] = useState<string | null>(null);
  const [examples, setExamples] = useState<Example[]>([]);
  const [resp, setResp] = useState<SearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const allowed = useMemo(() => ALL_STRATEGIES.filter((s) => !(s === "rm3" && retriever !== "bm25")), [retriever]);
  const active = strategies.filter((s) => allowed.includes(s));

  useEffect(() => {
    api.examples(dataset).then((ex) => {
      setExamples(ex);
      if (ex[0]) { setQuery(ex[0].text); setQueryId(ex[0].query_id); }
    }).catch(() => setExamples([]));
    setResp(null);
  }, [dataset]);

  const run = async () => {
    if (query.trim().length < 2 || active.length === 0) return;
    setLoading(true); setError(null);
    try {
      setResp(await api.search({ query, query_id: queryId, dataset, retriever, strategies: active, provider, k: 10 }));
    } catch (e) { setResp(null); setError(e instanceof Error ? e.message : String(e)); } finally { setLoading(false); }
  };

  const toggle = (s: string) => setStrategies((cur) => cur.includes(s) ? cur.filter((x) => x !== s) : [...cur, s]);
  const baseline = resp?.columns.find((c) => c.strategy === "none")?.metrics?.["ndcg@10"];
  const providerOk = health?.providers?.[provider]?.available;
  const isStatic = !!health?.static;

  return (
    <div>
      <SectionTitle eyebrow="Live demo" title="Playground"
        desc="Run one biomedical query through several reformulation strategies side by side. Relevant documents (from the official relevance judgments) are marked ✓." />

      {isStatic && (
        <div className="mb-6 flex gap-2 rounded-xl border border-primary/30 bg-primary-soft px-4 py-3 text-sm">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
          <span>
            <b>Online version:</b> results for the example queries were computed in advance by our system and are shown exactly as it produced them.
            Typing your own query needs the full version with the backend running locally.
          </span>
        </div>
      )}

      <Card className="mb-8 p-5">
        <div className="grid gap-4 sm:grid-cols-3">
          <label className="text-sm">
            <span className="mb-1 block text-muted-foreground">Dataset</span>
            <Select className="w-full" value={dataset} onChange={(e) => setDataset(e.target.value)}>
              {Object.entries(DATASET_META).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
            </Select>
          </label>
          <label className="text-sm">
            <span className="mb-1 block text-muted-foreground">Retriever</span>
            <Select className="w-full" value={retriever} onChange={(e) => setRetriever(e.target.value)}>
              {Object.entries(RETRIEVER_META).map(([k, v]) => <option key={k} value={k}>{v.label} — {v.role}</option>)}
            </Select>
          </label>
          <label className="text-sm">
            <span className="mb-1 block text-muted-foreground">LLM provider</span>
            <Select className="w-full" value={provider} onChange={(e) => setProvider(e.target.value)}>
              {["gemini", "groq"].map((p) => (
                <option key={p} value={p}>{PROVIDER_META[p].label} {health?.static ? `(precomputed · ${health.providers?.[p]?.model ?? ""})` : health?.providers?.[p]?.available ? `(${health.providers[p].model})` : "(cache only — no key)"}</option>
              ))}
            </Select>
          </label>
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          {allowed.map((s) => (
            <Chip key={s} active={strategies.includes(s)} color={strategyColor(s)} onClick={() => toggle(s)}>
              {STRATEGY_META[s].label}
            </Chip>
          ))}
        </div>

        <form className="mt-4 flex flex-col gap-2 sm:flex-row" onSubmit={(e) => { e.preventDefault(); run(); }}>
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <input value={query} onChange={(e) => { setQuery(e.target.value); setQueryId(null); }}
              placeholder="e.g. heart attack treatment"
              className="h-10 w-full rounded-xl border bg-card pl-9 pr-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring" />
          </div>
          <ExamplePicker examples={examples} onPick={(e) => { setQuery(e.text); setQueryId(e.query_id); }} />
          <Button type="submit" disabled={loading || active.length === 0}>{loading ? "Searching…" : "Search"}</Button>
        </form>
        <p className="mt-2 text-xs text-muted-foreground">
          {queryId ? <>Test query <code>{queryId}</code>: LLM text comes from the cache and relevance judgments are known.</>
            : isStatic ? <>Free-typed queries are not available in the online version. Pick one from <b>Example queries</b>.</>
            : <>Free-typed query: no relevance judgments{providerOk ? "; the LLM is called live once, then cached." : "; no API key, so LLM strategies are unavailable (the router falls back)."}</>}
        </p>
      </Card>

      {error && <div className="mb-6 rounded-xl border border-bad/40 bg-bad/10 p-4 text-sm">{error}</div>}

      {loading && (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          {active.map((s) => (
            <Card key={s} className="space-y-3 p-4">
              <Skeleton className="h-5 w-1/2" /><Skeleton className="h-16 w-full" />
              {Array.from({ length: 5 }).map((_, i) => <Skeleton key={i} className="h-10 w-full" />)}
            </Card>
          ))}
        </div>
      )}

      {!loading && resp && (
        <div className={cn("grid gap-4", resp.columns.length > 2 ? "md:grid-cols-2 xl:grid-cols-4" : "md:grid-cols-2")}>
          {resp.columns.map((c, i) => <Column key={c.strategy} col={c} baseline={baseline} index={i} />)}
        </div>
      )}

      {!loading && !resp && (
        <div className="rounded-2xl border border-dashed p-12 text-center text-muted-foreground">
          Pick an example query (or type your own) and press <b>Search</b>.
        </div>
      )}
    </div>
  );
}
