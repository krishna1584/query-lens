# QueryLens - result tables

All numbers produced by `scripts/04_run_experiments.py`. nDCG@10, Recall@100 and MRR@10 are x100. `*` = paired t-test vs. the original query, p < 0.05. `n` = number of test queries (LLM strategies use only queries with a cached LLM output; Δ is always computed against the original query on the same queries).

## SciFact

| Retriever | Strategy | LLM | n | nDCG@10 | Δ nDCG@10 | R@100 | MRR@10 | W/T/L | LLM ms (median) | Search ms (median) |
|---|---|---|---|---|---|---|---|---|---|---|
| BM25 | Original query | — | 300 | 68.6 | — | 91.3 | 64.9 | — | 0 | 0.8 |
| BM25 | RM3 (PRF) | — | 300 | 62.9* | -5.7 | 90.7 | 57.7 | 34/193/73 | 0 | 6.5 |
| BM25 | Query2doc | gemini | 80 | 69.6 | +2.5 | 92.5 | 64.9 | 14/61/5 | 1703 | 12.7 |
| BM25 | HyDE | gemini | 80 | 65.7 | -1.4 | 92.5 | 60.3 | 17/45/18 | 1703 | 13.8 |
| BM25 | Query2doc | groq | 80 | 70.1 | +3.0 | 91.2 | 65.5 | 12/63/5 | 544 | 12.0 |
| BM25 | HyDE | groq | 80 | 65.7 | -1.4 | 95.0 | 61.9 | 18/45/17 | 544 | 12.5 |
| Contriever (unsupervised) | Original query | — | 300 | 64.9 | — | 92.6 | 61.1 | — | 0 | 33.0 |
| Contriever (unsupervised) | Query2doc | gemini | 80 | 62.3 | -1.1 | 90.2 | 57.6 | 18/42/20 | 1703 | 52.3 |
| Contriever (unsupervised) | HyDE | gemini | 80 | 65.3 | +1.9 | 93.1 | 61.2 | 17/49/14 | 1703 | 77.5 |
| Contriever (unsupervised) | Query2doc | groq | 80 | 62.6 | -0.7 | 93.1 | 57.5 | 18/45/17 | 544 | 51.7 |
| Contriever (unsupervised) | HyDE | groq | 80 | 66.2 | +2.8 | 94.4 | 62.1 | 18/52/10 | 544 | 81.4 |
| BGE-small-en-v1.5 (supervised) | Original query | — | 300 | 71.3 | — | 94.2 | 68.2 | — | 0 | 41.3 |
| BGE-small-en-v1.5 (supervised) | Query2doc | gemini | 80 | 74.1 | +0.1 | 96.2 | 69.2 | 14/54/12 | 1703 | 45.0 |
| BGE-small-en-v1.5 (supervised) | HyDE | gemini | 80 | 75.5 | +1.5 | 97.5 | 70.6 | 16/55/9 | 1703 | 79.3 |
| BGE-small-en-v1.5 (supervised) | Query2doc | groq | 80 | 73.1 | -0.9 | 97.5 | 68.6 | 13/56/11 | 544 | 45.0 |
| BGE-small-en-v1.5 (supervised) | HyDE | groq | 80 | 75.7 | +1.7 | 98.8 | 71.2 | 13/58/9 | 544 | 76.5 |

## NFCorpus

| Retriever | Strategy | LLM | n | nDCG@10 | Δ nDCG@10 | R@100 | MRR@10 | W/T/L | LLM ms (median) | Search ms (median) |
|---|---|---|---|---|---|---|---|---|---|---|
| BM25 | Original query | — | 323 | 32.1 | — | 24.9 | 53.0 | — | 0 | 0.4 |
| BM25 | RM3 (PRF) | — | 323 | 34.3* | +2.2 | 31.5 | 52.6 | 93/171/59 | 0 | 5.2 |
| BM25 | Query2doc | gemini | 80 | 37.7* | +5.5 | 31.9 | 61.5 | 26/38/16 | 1669 | 12.5 |
| BM25 | HyDE | gemini | 80 | 31.6 | -0.6 | 29.7 | 50.5 | 22/31/27 | 1669 | 13.0 |
| BM25 | Query2doc | groq | 80 | 36.1* | +3.9 | 31.8 | 56.1 | 27/38/15 | 515 | 12.6 |
| BM25 | HyDE | groq | 80 | 30.1 | -2.1 | 27.4 | 46.3 | 24/32/24 | 515 | 12.0 |
| Contriever (unsupervised) | Original query | — | 323 | 31.7 | — | 29.4 | 50.6 | — | 0 | 33.1 |
| Contriever (unsupervised) | Query2doc | gemini | 80 | 26.4 | -3.8 | 29.6 | 43.1 | 20/32/28 | 1669 | 52.5 |
| Contriever (unsupervised) | HyDE | gemini | 80 | 30.9 | +0.6 | 29.3 | 46.1 | 24/38/18 | 1669 | 77.9 |
| Contriever (unsupervised) | Query2doc | groq | 80 | 25.2* | -5.0 | 31.4 | 41.6 | 19/33/28 | 515 | 48.8 |
| Contriever (unsupervised) | HyDE | groq | 80 | 30.0 | -0.3 | 32.6 | 45.4 | 24/36/20 | 515 | 86.6 |
| BGE-small-en-v1.5 (supervised) | Original query | — | 323 | 34.3 | — | 31.1 | 53.0 | — | 0 | 48.0 |
| BGE-small-en-v1.5 (supervised) | Query2doc | gemini | 80 | 38.1 | +3.6 | 33.5 | 59.0 | 26/37/17 | 1669 | 47.2 |
| BGE-small-en-v1.5 (supervised) | HyDE | gemini | 80 | 39.0* | +4.5 | 32.6 | 56.3 | 32/39/9 | 1669 | 96.6 |
| BGE-small-en-v1.5 (supervised) | Query2doc | groq | 80 | 36.6 | +2.1 | 34.0 | 55.1 | 29/33/18 | 515 | 50.7 |
| BGE-small-en-v1.5 (supervised) | HyDE | groq | 80 | 37.6* | +3.2 | 32.7 | 55.6 | 29/38/13 | 515 | 79.6 |

## Drift check: % of generated content words never seen in the corpus

| dataset | provider | strategy | % novel words |
|---|---|---|---|
| nfcorpus | gemini | hyde | 5.5 |
| nfcorpus | gemini | q2d | 5.5 |
| nfcorpus | groq | hyde | 4.3 |
| nfcorpus | groq | q2d | 4.3 |
| scifact | gemini | hyde | 4.3 |
| scifact | gemini | q2d | 4.3 |
| scifact | groq | hyde | 3.4 |
| scifact | groq | q2d | 3.4 |

## Router (held-out 70% split, latency budget 2500 ms)

| Dataset | Retriever | Label (dev) | LLM | n | Never nDCG | Always nDCG | Router nDCG | Never ms | Always ms | Router ms | Router chose |
|---|---|---|---|---|---|---|---|---|---|---|---|
| SciFact | bm25 | lexical | none (fallback) | 210 | 69.5 | — | 64.7 | 1 | — | 7 | rm3:210 |
| SciFact | bm25 | lexical | gemini | 70 | 69.1 | 71.8 | 72.0 | 1 | 1976 | 1520 | rm3:6, q2d:64 |
| SciFact | bm25 | lexical | groq | 70 | 69.1 | 72.4 | 72.4 | 1 | 701 | 546 | q2d:68, rm3:2 |
| SciFact | contriever | weak | none (fallback) | 210 | 65.6 | — | 65.6 | 39 | — | 39 | none:210 |
| SciFact | contriever | weak | gemini | 70 | 66.0 | 68.2 | 68.8 | 34 | 2041 | 1582 | none:6, hyde:64 |
| SciFact | contriever | weak | groq | 70 | 66.0 | 68.6 | 68.6 | 34 | 785 | 627 | hyde:68, none:2 |
| SciFact | bge | strong | none (fallback) | 210 | 72.0 | — | 72.0 | 42 | — | 42 | none:210 |
| SciFact | bge | strong | gemini | 70 | 77.6 | 78.5 | 77.2 | 43 | 2044 | 317 | none:58, q2d:12 |
| SciFact | bge | strong | groq | 70 | 77.6 | 79.8 | 78.8 | 43 | 767 | 129 | none:58, q2d:12 |
| NFCorpus | bm25 | lexical | none (fallback) | 226 | 31.1 | — | 33.1 | 0 | — | 6 | rm3:226 |
| NFCorpus | bm25 | lexical | gemini | 80 | 32.2 | 37.7 | 37.8 | 0 | 1791 | 1608 | q2d:77, rm3:3 |
| NFCorpus | bm25 | lexical | groq | 80 | 32.2 | 36.1 | 36.1 | 0 | 629 | 592 | q2d:79, rm3:1 |
| NFCorpus | contriever | weak | none (fallback) | 226 | 31.0 | — | 31.0 | 34 | — | 34 | none:226 |
| NFCorpus | contriever | weak | gemini | 80 | 30.3 | 30.9 | 30.6 | 35 | 1857 | 1673 | hyde:77, none:3 |
| NFCorpus | contriever | weak | groq | 80 | 30.3 | 30.0 | 30.0 | 35 | 742 | 704 | hyde:79, none:1 |
| NFCorpus | bge | strong | none (fallback) | 226 | 33.6 | — | 33.6 | 51 | — | 51 | none:226 |
| NFCorpus | bge | strong | gemini | 80 | 34.5 | 39.0 | 34.5 | 49 | 1878 | 49 | none:80 |
| NFCorpus | bge | strong | groq | 80 | 34.5 | 37.6 | 34.5 | 49 | 696 | 49 | none:80 |

## Baseline strength vs. gain

- **llm_only**: Pearson r = -0.018 (p = 0.9337, n = 24), slope = -0.003
- **all**: Pearson r = -0.124 (p = 0.5452, n = 26), slope = -0.019

## Paper claims → our findings

| Claim | Verdict | Evidence |
|---|---|---|
| 1 | partly | Baseline nDCG@10 vs. gain from LLM expansion: r = -0.02 (p = 0.934, n = 24); slope -0.00. |
| 2 | partly | Mean nDCG@10 change (q2d+HyDE): Contriever -0.7, BM25 +1.2, BGE +2.0 points. |
| 3 | partly | SciFact: RM3 -5.7* vs. BM25, best BM25+LLM +3.0; NFCorpus: RM3 +2.2* vs. BM25, best BM25+LLM +5.5. |
| 4 | supported | Median LLM time 1107 ms vs. median search time of the expanded query 49.8 ms (22x); 4.4% of generated content words never occur in the corpus; 380 per-query losses. |
| 5 | partly | Router within 0.5 points of the best of never/always in 8/12 settings and faster than always-expand in 12/12 (70% held-out split). |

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
