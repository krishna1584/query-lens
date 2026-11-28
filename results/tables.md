# QueryLens - result tables

All numbers produced by `scripts/04_run_experiments.py`. nDCG@10, Recall@100 and MRR@10 are x100. `*` = paired t-test vs. the original query, p < 0.05. `n` = number of test queries (LLM strategies use only queries with a cached LLM output; Δ is always computed against the original query on the same queries).

## SciFact

| Retriever | Strategy | LLM | n | nDCG@10 | Δ nDCG@10 | R@100 | MRR@10 | W/T/L | LLM ms (median) | Search ms (median) |
|---|---|---|---|---|---|---|---|---|---|---|
| BM25 | Original query | — | 300 | 68.6 | — | 91.3 | 64.9 | — | 0 | 0.7 |
| BM25 | RM3 (PRF) | — | 300 | 62.9* | -5.7 | 90.7 | 57.7 | 34/193/73 | 0 | 5.6 |
| BM25 | Query2doc | gemini | 30 | 64.2 | +4.9 | 90.0 | 58.6 | 6/22/2 | 1794 | 11.5 |
| BM25 | HyDE | gemini | 30 | 60.7 | +1.3 | 90.0 | 53.2 | 8/16/6 | 1794 | 11.9 |
| Contriever (unsupervised) | Original query | — | 300 | 64.9 | — | 92.6 | 61.1 | — | 0 | 32.3 |
| Contriever (unsupervised) | Query2doc | gemini | 30 | 55.1 | -1.2 | 86.7 | 48.0 | 9/14/7 | 1794 | 54.2 |
| Contriever (unsupervised) | HyDE | gemini | 30 | 56.4 | +0.0 | 93.3 | 49.9 | 8/16/6 | 1794 | 81.5 |
| BGE-small-en-v1.5 (supervised) | Original query | — | 300 | 71.3 | — | 94.2 | 68.2 | — | 0 | 36.6 |
| BGE-small-en-v1.5 (supervised) | Query2doc | gemini | 30 | 72.1 | +3.6 | 93.3 | 66.0 | 7/18/5 | 1794 | 46.9 |
| BGE-small-en-v1.5 (supervised) | HyDE | gemini | 30 | 73.4* | +5.0 | 96.7 | 67.0 | 8/19/3 | 1794 | 78.5 |

## NFCorpus

| Retriever | Strategy | LLM | n | nDCG@10 | Δ nDCG@10 | R@100 | MRR@10 | W/T/L | LLM ms (median) | Search ms (median) |
|---|---|---|---|---|---|---|---|---|---|---|
| BM25 | Original query | — | 323 | 32.1 | — | 24.9 | 53.0 | — | 0 | 0.4 |
| BM25 | RM3 (PRF) | — | 323 | 34.3* | +2.2 | 31.5 | 52.6 | 93/171/59 | 0 | 5.8 |
| BM25 | Query2doc | gemini | 30 | 24.0 | +3.4 | 23.0 | 47.8 | 8/17/5 | 1744 | 12.5 |
| BM25 | HyDE | gemini | 30 | 21.8 | +1.2 | 18.1 | 43.2 | 8/16/6 | 1744 | 13.8 |
| Contriever (unsupervised) | Original query | — | 323 | 31.7 | — | 29.4 | 50.6 | — | 0 | 33.3 |
| Contriever (unsupervised) | Query2doc | gemini | 30 | 18.4 | -5.1 | 21.5 | 36.7 | 8/13/9 | 1744 | 53.8 |
| Contriever (unsupervised) | HyDE | gemini | 30 | 24.3 | +0.8 | 21.8 | 42.1 | 9/17/4 | 1744 | 83.7 |
| BGE-small-en-v1.5 (supervised) | Original query | — | 323 | 34.3 | — | 31.1 | 53.0 | — | 0 | 36.2 |
| BGE-small-en-v1.5 (supervised) | Query2doc | gemini | 30 | 29.3* | +7.4 | 26.6 | 48.7 | 11/15/4 | 1744 | 45.9 |
| BGE-small-en-v1.5 (supervised) | HyDE | gemini | 30 | 27.6* | +5.7 | 27.8 | 43.6 | 11/17/2 | 1744 | 82.0 |

## Drift check: % of generated content words never seen in the corpus

| dataset | provider | strategy | % novel words |
|---|---|---|---|
| nfcorpus | gemini | hyde | 5.3 |
| nfcorpus | gemini | q2d | 5.3 |
| scifact | gemini | hyde | 4.7 |
| scifact | gemini | q2d | 4.7 |

## Router (held-out 70% split, latency budget 2500 ms)

| Dataset | Retriever | Label (dev) | LLM | n | Never nDCG | Always nDCG | Router nDCG | Never ms | Always ms | Router ms | Router chose |
|---|---|---|---|---|---|---|---|---|---|---|---|
| SciFact | bm25 | lexical | none (fallback) | 210 | 69.5 | — | 64.7 | 1 | — | 6 | rm3:210 |
| SciFact | bm25 | lexical | gemini | 20 | 62.5 | 69.2 | 69.8 | 1 | 2513 | 1439 | rm3:4, q2d:16 |
| SciFact | contriever | weak | none (fallback) | 210 | 65.6 | — | 65.6 | 35 | — | 35 | none:210 |
| SciFact | contriever | weak | gemini | 20 | 61.9 | 62.3 | 64.8 | 32 | 2582 | 1500 | none:4, hyde:16 |
| SciFact | bge | strong | none (fallback) | 210 | 72.0 | — | 72.0 | 38 | — | 38 | none:210 |
| SciFact | bge | strong | gemini | 20 | 78.3 | 82.9 | 76.4 | 35 | 2578 | 295 | none:17, q2d:3 |
| NFCorpus | bm25 | lexical | none (fallback) | 226 | 31.1 | — | 33.1 | 1 | — | 6 | rm3:226 |
| NFCorpus | bm25 | lexical | gemini | 30 | 20.6 | 24.0 | 24.0 | 0 | 1881 | 1692 | q2d:29, rm3:1 |
| NFCorpus | contriever | weak | none (fallback) | 226 | 31.0 | — | 31.0 | 35 | — | 35 | none:226 |
| NFCorpus | contriever | weak | gemini | 30 | 23.5 | 24.3 | 24.3 | 35 | 1952 | 1761 | hyde:29, none:1 |
| NFCorpus | bge | strong | none (fallback) | 226 | 33.6 | — | 33.6 | 38 | — | 38 | none:226 |
| NFCorpus | bge | strong | gemini | 30 | 22.0 | 27.6 | 22.0 | 37 | 1950 | 37 | none:30 |

## Baseline strength vs. gain

- **llm_only**: Pearson r = 0.061 (p = 0.8510, n = 12), slope = 0.010
- **all**: Pearson r = -0.151 (p = 0.6054, n = 14), slope = -0.028

## Paper claims → our findings

| Claim | Verdict | Evidence |
|---|---|---|
| 1 | not_supported | Baseline nDCG@10 vs. gain from LLM expansion: r = 0.06 (p = 0.851, n = 12); slope 0.01. |
| 2 | not_supported | Mean nDCG@10 change (q2d+HyDE): Contriever -1.4, BM25 +2.7, BGE +5.4 points. |
| 3 | partly | SciFact: RM3 -5.7* vs. BM25, best BM25+LLM +4.9; NFCorpus: RM3 +2.2* vs. BM25, best BM25+LLM +3.4. |
| 4 | supported | Median LLM time 1769 ms vs. median search 32.8 ms (54x); 5.0% of generated content words never occur in the corpus; 59 per-query losses. |
| 5 | partly | Router within 0.5 points of the best of never/always in 2/3 settings and faster than always-expand in 3/3 (70% held-out split). |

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
