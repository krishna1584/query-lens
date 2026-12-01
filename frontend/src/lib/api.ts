/**
 * Typed client for the FastAPI backend. All requests go to /api, which the
 * Vite dev server proxies to http://127.0.0.1:8000. No API keys in the frontend.
 *
 * Two modes:
 *   live   - the FastAPI backend is running (local development / full demo)
 *   static - no backend (e.g. hosted on Vercel): read the JSON files exported by
 *            scripts/06_export_static.py from /static-api/. Example queries work;
 *            free-typed queries need the live backend.
 */

export interface MainRow {
  dataset: string; retriever: string; strategy: string; provider: string; model: string | null;
  n_queries: number;
  "ndcg@10": number; "recall@100": number; "mrr@10": number;
  "base_ndcg@10": number; "base_recall@100": number; "base_mrr@10": number;
  "delta_ndcg@10": number;
  p_value: number | null; significant: boolean;
  wins: number; ties: number; losses: number;
  llm_ms_mean: number; llm_ms_median: number; search_ms_mean: number; search_ms_median: number;
  total_ms_mean: number; novel_term_rate: number | null;
}

export interface RouterResult { "ndcg@10": number; "recall@100": number; "mrr@10": number; ms: number; p_vs_never?: number | null }
export interface RouterRow {
  dataset: string; retriever: string; provider: string; n_queries: number; label: string;
  always_strategy: string; chosen_counts: Record<string, number>;
  results: { never: RouterResult; router: RouterResult; always?: RouterResult };
}

export interface Claim { id: number; verdict: "supported" | "partly" | "not_supported" | "pending"; evidence: string; rule?: string }

export interface CorrStats { n: number; pearson_r: number | null; p_value?: number; slope?: number; intercept?: number }
export interface Correlation {
  points: { dataset: string; retriever: string; strategy: string; provider: string; baseline: number; gain: number }[];
  all: CorrStats; llm_only: CorrStats;
}

export interface Example { query_id: string; text: string; kind: string; "delta_ndcg@10"?: number; retriever?: string; strategy?: string }

export interface Results {
  main_table: MainRow[] | null;
  router: { latency_budget_ms: number; labels: Record<string, Record<string, { label: string; dev_ndcg: number; bm25_dev_ndcg: number }>>; rows: RouterRow[] } | null;
  correlation: Correlation | null;
  claims: Claim[] | null;
  examples: Record<string, Example[]> | null;
  literature: { note: string; rows: { source: string; system: string; scifact: number | null; nfcorpus: number | null }[];
                latency: Record<string, string | number> } | null;
  run_info: any;
  provider_comparison: {
    dataset: string; retriever: string; strategy: string; n_queries: number; "base_ndcg@10": number;
    p_value: number | null;
    providers: Record<string, { model: string; "ndcg@10": number; "delta_ndcg@10": number; llm_ms_median: number }>;
  }[] | null;
  baselines: Record<string, Record<string, { all: Record<string, number>; dev: Record<string, number>; test: Record<string, number>; search_ms_per_query: number }>> | null;
}

export interface SearchDoc { rank: number; doc_id: string; title: string; snippet: string; score: number; is_relevant: boolean | null }
export interface SearchColumn {
  strategy: string; label: string; error: string | null;
  effective_strategy?: string; text?: string; added_terms?: string[]; notes?: string[];
  latency?: { llm_ms: number; search_ms: number };
  metrics?: { "ndcg@10": number; "recall@100": number; "mrr@10": number } | null;
  results?: SearchDoc[]; n_relevant?: number | null;
  llm?: { source: string; model: string } | null;
  router?: { chosen: string; planned: string; label: string; reasons: string[]; steps: { step: number; title: string; outcome: string }[] } | null;
}
export interface SearchResponse { query: string; query_id: string | null; columns: SearchColumn[] }

export interface Health {
  status: string; providers: Record<string, { available: boolean; model: string }>; results_available: boolean;
  static?: boolean;            // true when served from the static export
}

async function get<T>(url: string): Promise<T> {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
  return r.json();
}

// ------------------------------------------------------------------ mode detection
const STATIC = "/static-api";
type Mode = "live" | "static";
let modePromise: Promise<Mode> | null = null;

async function detectMode(): Promise<Mode> {
  if (import.meta.env.VITE_STATIC === "1") return "static";   // force static at build time
  if (import.meta.env.DEV) return "live";                      // `npm run dev`: always the backend
  try {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 4000);
    const r = await fetch("/api/health", { signal: ctrl.signal });
    clearTimeout(timer);
    // a static host answers /api/... with index.html (not JSON) or 404
    if (r.ok && (r.headers.get("content-type") ?? "").includes("application/json")) return "live";
  } catch { /* no backend */ }
  return "static";
}
export const getMode = () => (modePromise ??= detectMode());

/** Error shown when a free-typed query is searched in the static version. */
export class StaticModeError extends Error {}

type SearchBody = {
  query: string; query_id?: string | null; dataset: string; retriever: string;
  strategies: string[]; provider: string; k?: number;
};

async function staticSearch(body: SearchBody): Promise<SearchResponse> {
  if (!body.query_id) {
    throw new StaticModeError(
      "This online version only has the example queries (pick one from 'Example queries'). " +
      "Typing your own query needs the full version running locally with the backend.");
  }
  const url = `${STATIC}/search/${body.dataset}/${body.retriever}/${body.provider}/${encodeURIComponent(body.query_id)}.json`;
  const r = await fetch(url);
  if (!r.ok || !(r.headers.get("content-type") ?? "").includes("json")) {
    throw new StaticModeError("This query is not part of the static export. Pick one from 'Example queries'.");
  }
  const full: SearchResponse = await r.json();
  // the export holds every strategy; return only the requested ones, in order
  return {
    ...full,
    columns: body.strategies.map((s) => full.columns.find((c) => c.strategy === s)
      ?? { strategy: s, label: s, error: "Not available for this retriever" }),
  };
}

export const api = {
  mode: getMode,
  health: async () => (await getMode()) === "static" ? get<Health>(`${STATIC}/health.json`) : get<Health>("/api/health"),
  results: async () => (await getMode()) === "static" ? get<Results>(`${STATIC}/results.json`) : get<Results>("/api/results"),
  examples: async (dataset: string) => (await getMode()) === "static"
    ? get<Example[]>(`${STATIC}/examples/${dataset}.json`)
    : get<Example[]>(`/api/examples?dataset=${dataset}`),
  search: async (body: SearchBody): Promise<SearchResponse> => {
    if ((await getMode()) === "static") return staticSearch(body);
    const r = await fetch("/api/search", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
    if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
    return r.json();
  },
};
