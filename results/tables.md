# QueryLens - result tables

All numbers produced by `scripts/04_run_experiments.py`. nDCG@10, Recall@100 and MRR@10 are x100. `*` = paired t-test vs. the original query, p < 0.05. `n` = number of test queries (LLM strategies use only queries with a cached LLM output; Δ is always computed against the original query on the same queries).

## SciFact

| Retriever | Strategy | LLM | n | nDCG@10 | Δ nDCG@10 | R@100 | MRR@10 | W/T/L | LLM ms (median) | Search ms (median) |
|---|---|---|---|---|---|---|---|---|---|---|
| BM25 | Original query | — | 300 | 68.6 | — | 91.3 | 64.9 | — | 0 | 1.0 |
| BM25 | RM3 (PRF) | — | 300 | 62.9* | -5.7 | 90.7 | 57.7 | 34/193/73 | 0 | 7.9 |
| BM25 | Query2doc | gemini | 50 | 67.2 | +3.2 | 92.0 | 62.6 | 9/38/3 | 1725 | 16.7 |
| BM25 | HyDE | gemini | 50 | 64.6 | +0.5 | 90.0 | 58.4 | 12/28/10 | 1725 | 15.9 |
| Contriever (unsupervised) | Original query | — | 300 | 64.9 | — | 92.6 | 61.1 | — | 0 | 38.1 |
| Contriever (unsupervised) | Query2doc | gemini | 50 | 61.5 | +1.9 | 89.0 | 56.1 | 14/26/10 | 1725 | 51.8 |
| Contriever (unsupervised) | HyDE | gemini | 50 | 61.9 | +2.3 | 93.0 | 56.7 | 13/29/8 | 1725 | 75.1 |
| BGE-small-en-v1.5 (supervised) | Original query | — | 300 | 71.3 | — | 94.2 | 68.2 | — | 0 | 34.7 |
| BGE-small-en-v1.5 (supervised) | Query2doc | gemini | 50 | 73.1 | +2.9 | 96.0 | 67.2 | 12/31/7 | 1725 | 47.9 |
| BGE-small-en-v1.5 (supervised) | HyDE | gemini | 50 | 73.0 | +2.9 | 98.0 | 66.7 | 12/33/5 | 1725 | 79.8 |

## NFCorpus

| Retriever | Strategy | LLM | n | nDCG@10 | Δ nDCG@10 | R@100 | MRR@10 | W/T/L | LLM ms (median) | Search ms (median) |
|---|---|---|---|---|---|---|---|---|---|---|
| BM25 | Original query | — | 323 | 32.1 | — | 24.9 | 53.0 | — | 0 | 0.4 |
| BM25 | RM3 (PRF) | — | 323 | 34.3* | +2.2 | 31.5 | 52.6 | 93/171/59 | 0 | 5.0 |
| BM25 | Query2doc | gemini | 60 | 35.9* | +6.2 | 30.1 | 57.7 | 19/30/11 | 1669 | 12.4 |
| BM25 | HyDE | gemini | 60 | 31.8 | +2.1 | 27.3 | 51.5 | 19/26/15 | 1669 | 12.4 |
| Contriever (unsupervised) | Original query | — | 323 | 31.7 | — | 29.4 | 50.6 | — | 0 | 32.3 |
| Contriever (unsupervised) | Query2doc | gemini | 60 | 26.2 | -3.5 | 27.7 | 43.0 | 17/23/20 | 1669 | 50.6 |
| Contriever (unsupervised) | HyDE | gemini | 60 | 30.8 | +1.1 | 28.5 | 45.8 | 18/30/12 | 1669 | 76.7 |
| BGE-small-en-v1.5 (supervised) | Original query | — | 323 | 34.3 | — | 31.1 | 53.0 | — | 0 | 34.0 |
| BGE-small-en-v1.5 (supervised) | Query2doc | gemini | 60 | 37.8* | +5.5 | 32.2 | 59.4 | 21/30/9 | 1669 | 45.1 |
| BGE-small-en-v1.5 (supervised) | HyDE | gemini | 60 | 37.8* | +5.4 | 32.7 | 52.8 | 23/32/5 | 1669 | 75.3 |

## Drift check: % of generated content words never seen in the corpus

| dataset | provider | strategy | % novel words |
|---|---|---|---|
| nfcorpus | gemini | hyde | 5.7 |
| nfcorpus | gemini | q2d | 5.7 |
| scifact | gemini | hyde | 4.6 |
| scifact | gemini | q2d | 4.6 |

## Router (held-out 70% split, latency budget 2500 ms)

| Dataset | Retriever | Label (dev) | LLM | n | Never nDCG | Always nDCG | Router nDCG | Never ms | Always ms | Router ms | Router chose |
|---|---|---|---|---|---|---|---|---|---|---|---|
| SciFact | bm25 | lexical | none (fallback) | 210 | 69.5 | — | 64.7 | 1 | — | 8 | rm3:210 |
| SciFact | bm25 | lexical | gemini | 40 | 66.8 | 70.5 | 70.8 | 1 | 2094 | 1455 | rm3:5, q2d:35 |
| SciFact | contriever | weak | none (fallback) | 210 | 65.6 | — | 65.6 | 41 | — | 41 | none:210 |
| SciFact | contriever | weak | gemini | 40 | 63.2 | 66.2 | 67.1 | 38 | 2152 | 1510 | none:5, hyde:35 |
| SciFact | bge | strong | none (fallback) | 210 | 72.0 | — | 72.0 | 36 | — | 36 | none:210 |
| SciFact | bge | strong | gemini | 40 | 75.5 | 77.7 | 74.6 | 35 | 2159 | 352 | none:32, q2d:8 |
| NFCorpus | bm25 | lexical | none (fallback) | 226 | 31.1 | — | 33.1 | 0 | — | 5 | rm3:226 |
| NFCorpus | bm25 | lexical | gemini | 60 | 29.7 | 35.9 | 36.1 | 0 | 1784 | 1616 | q2d:58, rm3:2 |
| NFCorpus | contriever | weak | none (fallback) | 226 | 31.0 | — | 31.0 | 33 | — | 33 | none:226 |
| NFCorpus | contriever | weak | gemini | 60 | 29.7 | 30.8 | 30.8 | 33 | 1849 | 1680 | hyde:58, none:2 |
| NFCorpus | bge | strong | none (fallback) | 226 | 33.6 | — | 33.6 | 35 | — | 35 | none:226 |
| NFCorpus | bge | strong | gemini | 60 | 32.3 | 37.8 | 32.3 | 35 | 1848 | 35 | none:60 |

## Baseline strength vs. gain

- **llm_only**: Pearson r = -0.058 (p = 0.8580, n = 12), slope = -0.008
- **all**: Pearson r = -0.254 (p = 0.3805, n = 14), slope = -0.046

## Paper claims → our findings

| Claim | Verdict | Evidence |
|---|---|---|
| 1 | partly | Baseline nDCG@10 vs. gain from LLM expansion: r = -0.06 (p = 0.858, n = 12); slope -0.01. |
| 2 | not_supported | Mean nDCG@10 change (q2d+HyDE): Contriever +0.5, BM25 +3.0, BGE +4.2 points. |
| 3 | partly | SciFact: RM3 -5.7* vs. BM25, best BM25+LLM +3.2; NFCorpus: RM3 +2.2* vs. BM25, best BM25+LLM +6.2. |
| 4 | supported | Median LLM time 1697 ms vs. median search 33.1 ms (51x); 5.1% of generated content words never occur in the corpus; 115 per-query losses. |
| 5 | partly | Router within 0.5 points of the best of never/always in 4/6 settings and faster than always-expand in 6/6 (70% held-out split). |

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
