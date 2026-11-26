"""
Reference values REPORTED IN THE LITERATURE, copied from Table III of our paper.

These come from different setups (models, prompts, LLMs, index settings) and are
NOT directly comparable with our runs. They are shown side by side only to
compare the DIRECTION of the effect. nDCG@10 x 100; None = not reported.
"""

LITERATURE = {
    "note": ("Reported in literature (copied from our paper's Table III). Different "
             "setups - not directly comparable; shown for the direction of the effect."),
    "rows": [
        {"source": "HyDE paper",      "system": "Contriever",               "scifact": 64.9, "nfcorpus": None},
        {"source": "HyDE paper",      "system": "HyDE (Contriever)",        "scifact": 69.1, "nfcorpus": None},
        {"source": "Query2doc paper", "system": "BM25",                     "scifact": 66.5, "nfcorpus": 32.5},
        {"source": "Query2doc paper", "system": "BM25 + query2doc",         "scifact": 68.6, "nfcorpus": 34.9},
        {"source": "Query2doc paper", "system": "SimLM",                    "scifact": 62.4, "nfcorpus": 32.7},
        {"source": "Query2doc paper", "system": "SimLM + query2doc",        "scifact": 59.5, "nfcorpus": 32.1},
        {"source": "Query2doc paper", "system": "E5-base + KD",             "scifact": 70.4, "nfcorpus": 35.0},
        {"source": "Query2doc paper", "system": "E5-base + KD + query2doc", "scifact": 67.5, "nfcorpus": 35.2},
    ],
    "latency": {
        "source": "Query2doc paper (MS MARCO)",
        "bm25_search_ms": 16,
        "q2d_llm_ms": ">2000",
        "q2d_search_ms": 177,
    },
}
