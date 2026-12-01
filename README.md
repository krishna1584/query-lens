# QueryLens

**Does query reformulation actually help domain-specific retrieval? We test the claims of our own review paper.**

> Our paper reviewed the evidence and made claims. This project builds the system and checks whether those claims hold.

Paper: *Impact of Query Reformulation Strategies on Information Retrieval Performance in Domain-Specific Question Answering Systems*

QueryLens runs real experiments on two biomedical benchmarks (SciFact, NFCorpus) with three retrievers of different strength, five reformulation strategies and an implementation of our paper's Section VI framework (the *router*). A React web app shows everything. **Every number in the app comes from our own runs in `results/`.**

---

## What is inside

| | |
|---|---|
| **Datasets** | SciFact (5,183 docs, 300 test queries), NFCorpus (3,633 docs, 323 test queries), official BEIR test splits + qrels |
| **Retrievers** (weak → strong) | BM25 (`bm25s`), Contriever (`facebook/contriever`, unsupervised), BGE-small (`BAAI/bge-small-en-v1.5`, supervised) |
| **Strategies** | `none` (original), `rm3` (classical PRF, BM25 only), `q2d` (Query2doc), `hyde` (HyDE), `rewrite` (LLM rewrite), `router` (our framework) |
| **LLMs** | Gemini and Groq free APIs only. Every output is cached to disk; each query is sent at most once, ever |
| **Metrics** | nDCG@10, Recall@100, MRR@10 (`ir_measures`), paired t-test vs. original query, wins/ties/losses, LLM vs. search latency, drift check |

## Setup (Windows / macOS / Linux)

Requirements: **Python 3.10+**, **Node.js 18+**. Run everything from the `querylens/` folder.

```bash
# 1. Python environment
python -m venv .venv
.venv\Scripts\activate            # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
#    Optional, NVIDIA GPU: makes the one-off corpus encoding ~10x faster
#    pip install torch --index-url https://download.pytorch.org/whl/cu128 --force-reinstall --no-deps

# 2. API keys (free): copy the template and paste your keys into .env
copy .env.example .env            # macOS/Linux: cp .env.example .env
```

`.env` is gitignored. Never put keys in `.env.example` or in the frontend.

- Gemini key: <https://aistudio.google.com> → *Get API key*
- Groq key: <https://console.groq.com> → *API keys*

## Run the pipeline (scripts 01 → 05)

```bash
python scripts/01_prepare_data.py        # download SciFact + NFCorpus -> data/
python scripts/02_build_indexes.py       # BM25 index + dense embeddings, prints baselines
python scripts/03_generate_llm_cache.py --provider groq           # LLM outputs -> data/llm_cache/
python scripts/03_generate_llm_cache.py --provider gemini --dataset scifact --limit 60
python scripts/04_run_experiments.py     # all experiments -> results/*.json
python scripts/05_export_tables.py       # results/main_table.csv + results/tables.md
python scripts/06_export_static.py       # static copy for hosting without a backend (optional)
```

Notes on step 03:
- **Resumable and rate-limit aware.** Outputs are saved after every call; already-cached queries are skipped. When the daily free quota runs out the script stops cleanly; run the same command the next day to continue.
- `--limit N` picks the same N queries every time (fixed seed), so raising N later only adds new ones. LLM strategies are evaluated on the queries that have cached outputs (the `n` column), always compared against the original query **on those same queries**.
- **A second run makes zero API calls.** Steps 04/05 and the web app never call an LLM for dataset queries.

## Run the web app

Two terminals, both from `querylens/`:

```bash
# Terminal 1: API (loads indexes once, ~20 s)
.venv\Scripts\activate
uvicorn backend.main:app --port 8000

# Terminal 2: frontend
cd frontend
npm install        # first time only
npm run dev        # open http://localhost:5173
```

Works offline for dataset queries (everything comes from `data/` and `results/`). Free-typed queries in the Playground call the LLM live once (if a key is set) and are cached in `data/llm_cache/<provider>/live/`.

| Page | What it shows |
|---|---|
| **Overview** | Pitch, vocabulary-mismatch explainer, headline numbers, *paper claim → our finding* verdicts |
| **Playground** | One query through several strategies side by side: added words highlighted, relevant docs ✓, nDCG@10, LLM vs. search latency, the router's path and reasons |
| **Results** | Filterable main table, nDCG by strategy, baseline-strength-vs-gain scatter (Pearson r), latency vs. quality, win/tie/loss, literature comparison, Gemini vs. Groq, drift |
| **Framework** | Section VI as an interactive flowchart + router vs. never vs. always |
| **About** | Method, datasets, exact models and dates, limitations, team, paper PDF |

## Online (static) version, e.g. on Vercel

The full app needs the Python backend (~1.4 GB RAM for the two encoder models), which free hosting plans cannot run. So the online version is **static**:

1. `python scripts/06_export_static.py` runs the real backend code in offline mode (it never calls an LLM API) and saves its answers to `frontend/public/static-api/`: the results files plus the full Playground output for every example query, retriever and LLM.
2. A production build of the frontend (`npm run build`) checks for a backend at start-up. If none answers, it reads those files instead.

Everything works online except typing your own query in the Playground. For that, run the full version locally. Re-run step 06 whenever the results change.

Deploy on Vercel: import the GitHub repository, set **Root Directory = `querylens/frontend`**, keep the defaults (Vite, `npm run build`, output `dist`). `frontend/vercel.json` sends every page URL to the app. No environment variables or API keys are needed: the online version never calls an LLM.

To test the static version locally: `cd frontend && npm run build && npm run preview` (with the backend **not** running).

For the full local version, set `QUERYLENS_OFFLINE=1` before starting uvicorn if you want to disable live LLM calls (e.g. on a shared machine).

## How this maps to our paper

| Paper | Project |
|---|---|
| Claim: reformulation helps most for weak retrievers | Scatter of baseline nDCG@10 vs. gain with Pearson r (`results/correlation.json`) |
| Claim: LLM expansion helps unsupervised dense > BM25, can hurt strong dense | Contriever vs. BM25 vs. BGE with q2d / HyDE (`results/main_table.json`) |
| Claim: classical PRF still competitive | RM3 vs. LLM strategies on BM25 |
| Claim: LLM adds latency and drift | LLM time vs. search time; share of generated words absent from the corpus |
| Table III (literature values) | `results/literature.json`, shown side by side, labelled *not directly comparable* |
| Section VI framework ("not validated") | `core/reformulate/router.py`, evaluated on a held-out 70% split (`results/router.json`) |
| Section VIII future work ("controlled experiments … same baselines, metrics and significance tests") | This project |

Verdicts for the five claims are computed by `scripts/04_run_experiments.py` with fixed rules (stated in `results/claims.json`). If a result contradicts the paper, the app says so: that is a valid finding.

## Project structure

```
querylens/
  .env.example            # GEMINI_API_KEY=, GROQ_API_KEY=
  requirements.txt
  core/
    config.py             # paths, datasets, retriever models (one place to change things)
    datasets.py           # load corpus, queries, qrels, dev/test split
    retrievers.py         # BM25, dense (weak / strong)
    metrics.py            # nDCG@10, Recall@100, MRR@10
    providers.py          # Gemini, Groq + disk cache, retries, rate limiting
    literature.py         # reference values from our paper's Table III
    reformulate/
      prompts.py          # fixed prompt templates
      strategies.py       # none, rm3, q2d, hyde, rewrite
      router.py           # Section VI framework
  scripts/01..06_*.py     # the pipeline (06 = static export for hosting)
  backend/main.py         # FastAPI
  results/                # all experiment outputs (JSON, CSV, Markdown)
  frontend/               # Vite + React + TypeScript + Tailwind + Recharts
```

## Implementation notes

- **Data source.** The BEIR files are downloaded from the BEIR team's HuggingFace mirror (`huggingface.co/datasets/BeIR`), the same data as the original zips.
- **BM25.** `bm25s` (k1 = 1.5, b = 0.75, English stopwords, Snowball stemmer), title + abstract. Repeated query terms are weighted by count (as in Lucene), which is how Query2doc's "query × 5 + passage" and RM3's weighted query are scored.
- **Contriever** uses raw inner product on mean-pooled vectors, as in its original evaluation and the HyDE paper; **BGE** uses cosine similarity with its official query instruction.
- **Query2doc and HyDE share one LLM passage per query** (one prompt, `core/reformulate/prompts.py`). They differ in how it is used: Query2doc = query × 5 + passage (sparse) or query + passage (dense); HyDE = mean of query and passage vectors (dense) or the passage alone (sparse). This halves API usage and makes the comparison fairer.
- **Router** (Steps 1–4, 6): weak/strong labels from a 30% dev split (seed 42) → weak/lexical: expand (HyDE for dense, Query2doc for BM25) → strong: no expansion unless the query is longer than 15 tokens → if the LLM fails or exceeds the 2.5 s budget: RM3 for BM25, original query for dense → expansion capped at 128 tokens, every decision logged with reasons.

## Limitations

Small test sets; free-tier LLMs with strict rate limits; laptop hardware; the drift check is a rough proxy; literature numbers come from different setups; framework steps 5 and 7 are not implemented.
