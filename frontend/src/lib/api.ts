/**
 * Typed client for the FastAPI backend. All requests go to /api, which the
 * Vite dev server proxies to http://127.0.0.1:8000. No API keys in the frontend.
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

export interface Health { status: string; providers: Record<string, { available: boolean; model: string }>; results_available: boolean }

async function get<T>(url: string): Promise<T> {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
  return r.json();
}

export const api = {
  health: () => get<Health>("/api/health"),
  results: () => get<Results>("/api/results"),
  examples: (dataset: string) => get<Example[]>(`/api/examples?dataset=${dataset}`),
  search: async (body: {
    query: string; query_id?: string | null; dataset: string; retriever: string;
    strategies: string[]; provider: string; k?: number;
  }): Promise<SearchResponse> => {
    const r = await fetch("/api/search", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
    if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
    return r.json();
  },
};
