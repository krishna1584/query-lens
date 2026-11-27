# QueryLens - result tables

All numbers produced by `scripts/04_run_experiments.py`. nDCG@10, Recall@100 and MRR@10 are x100. `*` = paired t-test vs. the original query, p < 0.05. `n` = number of test queries (LLM strategies use only queries with a cached LLM output; Δ is always computed against the original query on the same queries).

## SciFact

| Retriever | Strategy | LLM | n | nDCG@10 | Δ nDCG@10 | R@100 | MRR@10 | W/T/L | LLM ms (median) | Search ms (median) |
|---|---|---|---|---|---|---|---|---|---|---|
| BM25 | Original query | — | 300 | 68.6 | — | 91.3 | 64.9 | — | 0 | 0.7 |
| BM25 | RM3 (PRF) | — | 300 | 62.9* | -5.7 | 90.7 | 57.7 | 34/193/73 | 0 | 5.7 |
| BM25 | Query2doc | gemini | 30 | 64.2 | +4.9 | 90.0 | 58.6 | 6/22/2 | 1794 | 12.4 |
| BM25 | HyDE | gemini | 30 | 60.7 | +1.3 | 90.0 | 53.2 | 8/16/6 | 1794 | 11.4 |
| Contriever (unsupervised) | Original query | — | 300 | 64.9 | — | 92.6 | 61.1 | — | 0 | 36.2 |
| Contriever (unsupervised) | Query2doc | gemini | 30 | 55.1 | -1.2 | 86.7 | 48.0 | 9/14/7 | 1794 | 53.3 |
| Contriever (unsupervised) | HyDE | gemini | 30 | 56.4 | +0.0 | 93.3 | 49.9 | 8/16/6 | 1794 | 85.8 |
| BGE-small-en-v1.5 (supervised) | Original query | — | 300 | 71.3 | — | 94.2 | 68.2 | — | 0 | 34.8 |
| BGE-small-en-v1.5 (supervised) | Query2doc | gemini | 30 | 72.1 | +3.6 | 93.3 | 66.0 | 7/18/5 | 1794 | 44.9 |
| BGE-small-en-v1.5 (supervised) | HyDE | gemini | 30 | 73.4* | +5.0 | 96.7 | 67.0 | 8/19/3 | 1794 | 81.0 |

## NFCorpus

| Retriever | Strategy | LLM | n | nDCG@10 | Δ nDCG@10 | R@100 | MRR@10 | W/T/L | LLM ms (median) | Search ms (median) |
|---|---|---|---|---|---|---|---|---|---|---|
| BM25 | Original query | — | 323 | 32.1 | — | 24.9 | 53.0 | — | 0 | 0.4 |
| BM25 | RM3 (PRF) | — | 323 | 34.3* | +2.2 | 31.5 | 52.6 | 93/171/59 | 0 | 4.9 |
| Contriever (unsupervised) | Original query | — | 323 | 31.7 | — | 29.4 | 50.6 | — | 0 | 31.8 |
| BGE-small-en-v1.5 (supervised) | Original query | — | 323 | 34.3 | — | 31.1 | 53.0 | — | 0 | 33.5 |

## Drift check: % of generated content words never seen in the corpus

| dataset | provider | strategy | % novel words |
|---|---|---|---|
| scifact | gemini | hyde | 4.7 |
| scifact | gemini | q2d | 4.7 |

## Router (held-out 70% split, latency budget 2500 ms)

| Dataset | Retriever | Label (dev) | LLM | n | Never nDCG | Always nDCG | Router nDCG | Never ms | Always ms | Router ms | Router chose |
|---|---|---|---|---|---|---|---|---|---|---|---|
| SciFact | bm25 | lexical | none (fallback) | 210 | 69.5 | — | 64.7 | 1 | — | 6 | rm3:210 |
| SciFact | bm25 | lexical | gemini | 20 | 62.5 | 69.2 | 69.8 | 1 | 2511 | 1437 | rm3:4, q2d:16 |
| SciFact | contriever | weak | none (fallback) | 210 | 65.6 | — | 65.6 | 41 | — | 41 | none:210 |
| SciFact | contriever | weak | gemini | 20 | 61.9 | 62.3 | 64.8 | 37 | 2592 | 1509 | none:4, hyde:16 |
| SciFact | bge | strong | none (fallback) | 210 | 72.0 | — | 72.0 | 37 | — | 37 | none:210 |
| SciFact | bge | strong | gemini | 20 | 78.3 | 82.9 | 76.4 | 36 | 2581 | 296 | none:17, q2d:3 |
| NFCorpus | bm25 | lexical | none (fallback) | 226 | 31.1 | — | 33.1 | 0 | — | 5 | rm3:226 |
| NFCorpus | contriever | weak | none (fallback) | 226 | 31.0 | — | 31.0 | 33 | — | 33 | none:226 |
| NFCorpus | bge | strong | none (fallback) | 226 | 33.6 | — | 33.6 | 34 | — | 34 | none:226 |

## Baseline strength vs. gain

- **llm_only**: Pearson r = 0.737 (p = 0.0947, n = 6), slope = 0.343
- **all**: Pearson r = -0.076 (p = 0.8575, n = 8), slope = -0.023

## Paper claims → our findings

| Claim | Verdict | Evidence |
|---|---|---|
| 1 | not_supported | Baseline nDCG@10 vs. gain from LLM expansion: r = 0.74 (p = 0.095, n = 6); slope 0.34. |
| 2 | not_supported | Mean nDCG@10 change (q2d+HyDE): Contriever -0.6, BM25 +3.1, BGE +4.3 points. |
| 3 | partly | SciFact: RM3 -5.7* vs. BM25, best BM25+LLM +4.9; NFCorpus: RM3 +2.2* vs. BM25. |
| 4 | supported | Median LLM time 1794 ms vs. median search 32.6 ms (55x); 4.7% of generated content words never occur in the corpus; 29 per-query losses. |
| 5 | pending | Router is evaluated only on held-out test-split queries with LLM outputs: 20 so far, need >= 30. Run scripts/03 with --split test, then 04. |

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
