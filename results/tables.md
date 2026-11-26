# QueryLens - result tables

All numbers produced by `scripts/04_run_experiments.py`. nDCG@10, Recall@100 and MRR@10 are x100. `*` = paired t-test vs. the original query, p < 0.05. `n` = number of test queries (LLM strategies use only queries with a cached LLM output; Δ is always computed against the original query on the same queries).

## SciFact

| Retriever | Strategy | LLM | n | nDCG@10 | Δ nDCG@10 | R@100 | MRR@10 | W/T/L | LLM ms (median) | Search ms (median) |
|---|---|---|---|---|---|---|---|---|---|---|
| BM25 | Original query | — | 300 | 68.6 | — | 91.3 | 64.9 | — | 0 | 0.7 |
| BM25 | RM3 (PRF) | — | 300 | 62.9* | -5.7 | 90.7 | 57.7 | 34/193/73 | 0 | 5.2 |
| BM25 | Query2doc | gemini | 10 | 54.3 | +1.3 | 90.0 | 49.2 | 1/9/0 | 1758 | 11.2 |
| BM25 | HyDE | gemini | 10 | 53.6 | +0.6 | 80.0 | 45.0 | 2/7/1 | 1758 | 10.8 |
| Contriever (unsupervised) | Original query | — | 300 | 64.9 | — | 92.6 | 61.1 | — | 0 | 26.9 |
| Contriever (unsupervised) | Query2doc | gemini | 10 | 43.2 | -2.0 | 80.0 | 34.6 | 2/6/2 | 1758 | 52.5 |
| Contriever (unsupervised) | HyDE | gemini | 10 | 44.6 | -0.5 | 90.0 | 36.4 | 2/6/2 | 1758 | 65.9 |
| BGE-small-en-v1.5 (supervised) | Original query | — | 300 | 71.3 | — | 94.2 | 68.2 | — | 0 | 27.5 |
| BGE-small-en-v1.5 (supervised) | Query2doc | gemini | 10 | 58.3 | +9.5 | 90.0 | 48.1 | 3/5/2 | 1758 | 38.8 |
| BGE-small-en-v1.5 (supervised) | HyDE | gemini | 10 | 54.4 | +5.7 | 90.0 | 43.6 | 3/5/2 | 1758 | 67.9 |

## NFCorpus

| Retriever | Strategy | LLM | n | nDCG@10 | Δ nDCG@10 | R@100 | MRR@10 | W/T/L | LLM ms (median) | Search ms (median) |
|---|---|---|---|---|---|---|---|---|---|---|
| BM25 | Original query | — | 323 | 32.1 | — | 24.9 | 53.0 | — | 0 | 0.6 |
| BM25 | RM3 (PRF) | — | 323 | 34.3* | +2.2 | 31.5 | 52.6 | 93/171/59 | 0 | 7.6 |
| Contriever (unsupervised) | Original query | — | 323 | 31.7 | — | 29.4 | 50.6 | — | 0 | 33.5 |
| BGE-small-en-v1.5 (supervised) | Original query | — | 323 | 34.3 | — | 31.1 | 53.0 | — | 0 | 33.7 |

## Drift check: % of generated content words never seen in the corpus

| dataset | provider | strategy | % novel words |
|---|---|---|---|
| scifact | gemini | hyde | 5.4 |
| scifact | gemini | q2d | 5.4 |

## Router (held-out 70% split, latency budget 2500 ms)

| Dataset | Retriever | Label (dev) | LLM | n | Never nDCG | Always nDCG | Router nDCG | Never ms | Always ms | Router ms | Router chose |
|---|---|---|---|---|---|---|---|---|---|---|---|
| SciFact | bm25 | lexical | none (fallback) | 210 | 69.5 | — | 64.7 | 1 | — | 5 | rm3:210 |
| SciFact | contriever | weak | none (fallback) | 210 | 65.6 | — | 65.6 | 31 | — | 31 | none:210 |
| SciFact | bge | strong | none (fallback) | 210 | 72.0 | — | 72.0 | 31 | — | 31 | none:210 |
| NFCorpus | bm25 | lexical | none (fallback) | 226 | 31.1 | — | 33.1 | 1 | — | 7 | rm3:226 |
| NFCorpus | contriever | weak | none (fallback) | 226 | 31.0 | — | 31.0 | 34 | — | 34 | none:226 |
| NFCorpus | bge | strong | none (fallback) | 226 | 33.6 | — | 33.6 | 34 | — | 34 | none:226 |

## Baseline strength vs. gain

- **llm_only**: not enough points (n = 0)
- **all**: not enough points (n = 2)

## Paper claims → our findings

| Claim | Verdict | Evidence |
|---|---|---|
| 1 | pending | Too few LLM outputs so far (max 10 queries per setting; need >= 30). Run scripts/03, then 04. |
| 2 | pending | Too few LLM outputs so far (max 10 queries per setting; need >= 30). Run scripts/03, then 04. |
| 3 | partly | SciFact: RM3 -5.7* vs. BM25; NFCorpus: RM3 +2.2* vs. BM25. |
| 4 | pending | Too few LLM outputs so far (max 10 queries per setting; need >= 30). Run scripts/03, then 04. |
| 5 | pending | Too few LLM outputs so far (max 10 queries per setting; need >= 30). Run scripts/03, then 04. |

## Reported in literature (not directly comparable)

Reported in literature (copied from our paper's Table III). Different setups - not directly comparable; shown for the direction of the effect.

| source | system | scifact | nfcorpus |
|---|---|---|---|
| HyDE paper | Contriever | 64.9 | — |
| HyDE paper | HyDE (Contriever) | 69.1 | — |
| Query2doc paper | BM25 | 66.5 | 32.5 |
| Query2doc paper | BM25 + query2doc | 68.6 | 34.9 |
| Query2doc paper | SimLM | 62.4 | 32.7 |
| Query2doc paper | SimLM + query2doc | 59.5 | 32.1 |
| Query2doc paper | E5-base + KD | 70.4 | 35.0 |
| Query2doc paper | E5-base + KD + query2doc | 67.5 | 35.2 |
