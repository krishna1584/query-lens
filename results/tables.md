# QueryLens - result tables

All numbers produced by `scripts/04_run_experiments.py`. nDCG@10, Recall@100 and MRR@10 are x100. `*` = paired t-test vs. the original query, p < 0.05. `n` = number of test queries (LLM strategies use only queries with a cached LLM output; Δ is always computed against the original query on the same queries).

## SciFact

| Retriever | Strategy | LLM | n | nDCG@10 | Δ nDCG@10 | R@100 | MRR@10 | W/T/L | LLM ms (median) | Search ms (median) |
|---|---|---|---|---|---|---|---|---|---|---|
| BM25 | Original query | — | 300 | 68.6 | — | 91.3 | 64.9 | — | 0 | 0.5 |
| BM25 | RM3 (PRF) | — | 300 | 62.9* | -5.7 | 90.7 | 57.7 | 34/193/73 | 0 | 4.0 |
| BM25 | Query2doc | gemini | 80 | 69.6 | +2.5 | 92.5 | 64.9 | 14/61/5 | 1703 | 6.8 |
| BM25 | HyDE | gemini | 80 | 65.7 | -1.4 | 92.5 | 60.3 | 17/45/18 | 1703 | 6.0 |
| Contriever (unsupervised) | Original query | — | 300 | 64.9 | — | 92.6 | 61.1 | — | 0 | 23.3 |
| Contriever (unsupervised) | Query2doc | gemini | 80 | 62.3 | -1.1 | 90.2 | 57.6 | 18/42/20 | 1703 | 47.4 |
| Contriever (unsupervised) | HyDE | gemini | 80 | 65.3 | +1.9 | 93.1 | 61.2 | 17/49/14 | 1703 | 56.2 |
| BGE-small-en-v1.5 (supervised) | Original query | — | 300 | 71.3 | — | 94.2 | 68.2 | — | 0 | 24.2 |
| BGE-small-en-v1.5 (supervised) | Query2doc | gemini | 80 | 74.1 | +0.1 | 96.2 | 69.2 | 14/54/12 | 1703 | 22.6 |
| BGE-small-en-v1.5 (supervised) | HyDE | gemini | 80 | 75.5 | +1.5 | 97.5 | 70.6 | 16/55/9 | 1703 | 40.0 |

## NFCorpus

| Retriever | Strategy | LLM | n | nDCG@10 | Δ nDCG@10 | R@100 | MRR@10 | W/T/L | LLM ms (median) | Search ms (median) |
|---|---|---|---|---|---|---|---|---|---|---|
| BM25 | Original query | — | 323 | 32.1 | — | 24.9 | 53.0 | — | 0 | 0.2 |
| BM25 | RM3 (PRF) | — | 323 | 34.3* | +2.2 | 31.5 | 52.6 | 93/171/59 | 0 | 2.6 |
| BM25 | Query2doc | gemini | 80 | 37.7* | +5.5 | 31.9 | 61.5 | 26/38/16 | 1669 | 6.6 |
| BM25 | HyDE | gemini | 80 | 31.6 | -0.6 | 29.7 | 50.5 | 22/31/27 | 1669 | 6.2 |
| BM25 | Query2doc | groq | 20 | 23.8 | +3.2 | 30.6 | 40.0 | 6/10/4 | 2747 | 6.3 |
| BM25 | HyDE | groq | 20 | 24.6 | +3.9 | 23.0 | 44.3 | 8/8/4 | 2747 | 6.0 |
| Contriever (unsupervised) | Original query | — | 323 | 31.7 | — | 29.4 | 50.6 | — | 0 | 16.1 |
| Contriever (unsupervised) | Query2doc | gemini | 80 | 26.4 | -3.8 | 29.6 | 43.1 | 20/32/28 | 1669 | 45.7 |
| Contriever (unsupervised) | HyDE | gemini | 80 | 30.9 | +0.6 | 29.3 | 46.1 | 24/38/18 | 1669 | 56.3 |
| Contriever (unsupervised) | Query2doc | groq | 20 | 18.2 | -7.8 | 28.4 | 37.2 | 4/9/7 | 2747 | 42.2 |
| Contriever (unsupervised) | HyDE | groq | 20 | 19.8 | -6.1 | 32.2 | 38.6 | 4/10/6 | 2747 | 53.1 |
| BGE-small-en-v1.5 (supervised) | Original query | — | 323 | 34.3 | — | 31.1 | 53.0 | — | 0 | 17.2 |
| BGE-small-en-v1.5 (supervised) | Query2doc | gemini | 80 | 38.1 | +3.6 | 33.5 | 59.0 | 26/37/17 | 1669 | 24.3 |
| BGE-small-en-v1.5 (supervised) | HyDE | gemini | 80 | 39.0* | +4.5 | 32.6 | 56.3 | 32/39/9 | 1669 | 39.0 |
| BGE-small-en-v1.5 (supervised) | Query2doc | groq | 20 | 30.8* | +7.3 | 31.4 | 50.8 | 7/10/3 | 2747 | 21.7 |
| BGE-small-en-v1.5 (supervised) | HyDE | groq | 20 | 28.8* | +5.3 | 33.4 | 50.0 | 7/10/3 | 2747 | 37.1 |

## Drift check: % of generated content words never seen in the corpus

| dataset | provider | strategy | % novel words |
|---|---|---|---|
| nfcorpus | gemini | hyde | 5.5 |
| nfcorpus | gemini | q2d | 5.5 |
| nfcorpus | groq | hyde | 4.7 |
| nfcorpus | groq | q2d | 4.7 |
| scifact | gemini | hyde | 4.3 |
| scifact | gemini | q2d | 4.3 |

## Router (held-out 70% split, latency budget 2500 ms)

| Dataset | Retriever | Label (dev) | LLM | n | Never nDCG | Always nDCG | Router nDCG | Never ms | Always ms | Router ms | Router chose |
|---|---|---|---|---|---|---|---|---|---|---|---|
| SciFact | bm25 | lexical | none (fallback) | 210 | 69.5 | — | 64.7 | 1 | — | 4 | rm3:210 |
| SciFact | bm25 | lexical | gemini | 70 | 69.1 | 71.8 | 72.0 | 1 | 1970 | 1514 | rm3:6, q2d:64 |
| SciFact | contriever | weak | none (fallback) | 210 | 65.6 | — | 65.6 | 27 | — | 27 | none:210 |
| SciFact | contriever | weak | gemini | 70 | 66.0 | 68.2 | 68.8 | 25 | 2018 | 1560 | none:6, hyde:64 |
| SciFact | bge | strong | none (fallback) | 210 | 72.0 | — | 72.0 | 26 | — | 26 | none:210 |
| SciFact | bge | strong | gemini | 70 | 77.6 | 78.5 | 77.2 | 26 | 2004 | 308 | none:58, q2d:12 |
| NFCorpus | bm25 | lexical | none (fallback) | 226 | 31.1 | — | 33.1 | 0 | — | 3 | rm3:226 |
| NFCorpus | bm25 | lexical | gemini | 80 | 32.2 | 37.7 | 37.8 | 0 | 1785 | 1602 | q2d:77, rm3:3 |
| NFCorpus | bm25 | lexical | groq | 20 | 20.7 | 23.8 | 23.9 | 0 | 3951 | 341 | q2d:10, rm3:10 |
| NFCorpus | contriever | weak | none (fallback) | 226 | 31.0 | — | 31.0 | 17 | — | 17 | none:226 |
| NFCorpus | contriever | weak | gemini | 80 | 30.3 | 30.9 | 30.6 | 17 | 1837 | 1652 | hyde:77, none:3 |
| NFCorpus | contriever | weak | groq | 20 | 26.0 | 19.8 | 20.0 | 19 | 3996 | 371 | hyde:10, none:10 |
| NFCorpus | bge | strong | none (fallback) | 226 | 33.6 | — | 33.6 | 18 | — | 18 | none:226 |
| NFCorpus | bge | strong | gemini | 80 | 34.5 | 39.0 | 34.5 | 18 | 1820 | 18 | none:80 |
| NFCorpus | bge | strong | groq | 20 | 23.5 | 28.8 | 23.5 | 18 | 3983 | 18 | none:20 |

## Baseline strength vs. gain

- **llm_only**: Pearson r = -0.150 (p = 0.6424, n = 12), slope = -0.021
- **all**: Pearson r = -0.300 (p = 0.2965, n = 14), slope = -0.049

## Paper claims → our findings

| Claim | Verdict | Evidence |
|---|---|---|
| 1 | partly | Baseline nDCG@10 vs. gain from LLM expansion: r = -0.15 (p = 0.642, n = 12); slope -0.02. |
| 2 | not_supported | Mean nDCG@10 change (q2d+HyDE): Contriever -0.6, BM25 +1.5, BGE +2.4 points. |
| 3 | partly | SciFact: RM3 -5.7* vs. BM25, best BM25+LLM +2.5; NFCorpus: RM3 +2.2* vs. BM25, best BM25+LLM +5.5. |
| 4 | supported | Median LLM time 1686 ms vs. median search time of the expanded query 31.7 ms (53x); 4.9% of generated content words never occur in the corpus; 193 per-query losses. |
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
