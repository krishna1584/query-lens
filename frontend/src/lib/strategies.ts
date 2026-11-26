/**
 * One consistent colour + label per strategy, used by EVERY chart, badge and
 * column in the app, so "HyDE" always looks the same everywhere.
 * Colours are CSS variables (index.css) with separate light/dark steps, taken
 * from a colour-blind-validated categorical palette.
 */
export const STRATEGY_META: Record<string, { label: string; short: string; color: string; llm: boolean }> = {
  none:    { label: "Original query", short: "None",    color: "var(--s-none)", llm: false },
  rm3:     { label: "RM3 (PRF)",      short: "RM3",     color: "var(--s-rm3)", llm: false },
  q2d:     { label: "Query2doc",      short: "Q2D",     color: "var(--s-q2d)", llm: true },
  hyde:    { label: "HyDE",           short: "HyDE",    color: "var(--s-hyde)", llm: true },
  rewrite: { label: "LLM rewrite",    short: "Rewrite", color: "var(--s-rewrite)", llm: true },
  router:  { label: "Router",         short: "Router",  color: "var(--s-router)", llm: true },
};

export const RETRIEVER_META: Record<string, { label: string; short: string; role: string }> = {
  bm25:       { label: "BM25",                     short: "BM25",       role: "sparse baseline" },
  contriever: { label: "Contriever (unsupervised)", short: "Contriever", role: "weak dense" },
  bge:        { label: "BGE-small (supervised)",    short: "BGE",        role: "strong dense" },
};

export const DATASET_META: Record<string, { label: string }> = {
  scifact: { label: "SciFact" },
  nfcorpus: { label: "NFCorpus" },
};

export const PROVIDER_META: Record<string, { label: string }> = {
  "-": { label: "—" },
  gemini: { label: "Gemini" },
  groq: { label: "Groq" },
};

export const strategyColor = (s: string) => STRATEGY_META[s]?.color ?? "var(--s-none)";
export const strategyLabel = (s: string) => STRATEGY_META[s]?.label ?? s;
