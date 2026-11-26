"""
Central configuration: paths, datasets and retriever model settings.

Everything that other modules need to agree on lives here, so a teammate
can change e.g. the strong dense model in ONE place.
"""
from pathlib import Path

# ---------------------------------------------------------------- paths
ROOT = Path(__file__).resolve().parent.parent          # querylens/
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"                             # downloaded zips (untouched)
INDEX_DIR = DATA_DIR / "indexes"                       # BM25 indexes
EMB_DIR = DATA_DIR / "embeddings"                      # dense corpus vectors (.npy)
CACHE_DIR = DATA_DIR / "llm_cache"                     # every LLM output, on disk
RESULTS_DIR = ROOT / "results"

# ---------------------------------------------------------------- datasets
# Official BEIR releases, from the BEIR team's HuggingFace organisation
# (the same data as the original BEIR zips; that university server is often down).
HF_BASE = "https://huggingface.co/datasets/BeIR"
BEIR_FILES = {
    "corpus":  HF_BASE + "/{name}/resolve/main/corpus/corpus-00000-of-00001.parquet",
    "queries": HF_BASE + "/{name}/resolve/main/queries/queries-00000-of-00001.parquet",
    "qrels":   HF_BASE + "/{name}-qrels/resolve/main/test.tsv",
}

DATASETS = {
    "scifact":  {"label": "SciFact",  "domain": "Scientific claims / biomedical"},
    "nfcorpus": {"label": "NFCorpus", "domain": "Nutrition / medical"},
}

# Router dev/test split (Section 7, Step 1): 30% of test queries are held out
# to label retrievers weak/strong; router results are reported on the other 70%.
SPLIT_SEED = 42
DEV_FRACTION = 0.30

# ---------------------------------------------------------------- retrievers
# "kind" tells retrievers.py which implementation to use.
# For dense models we store the exact prefixes each model was trained with.
RETRIEVERS = {
    "bm25": {
        "label": "BM25",
        "kind": "sparse",
        "role": "sparse baseline",
    },
    "contriever": {
        "label": "Contriever (unsupervised)",
        "kind": "dense",
        "role": "weak dense",
        "model": "facebook/contriever",
        "query_prefix": "",
        "passage_prefix": "",
        # Contriever was trained and evaluated (incl. in the HyDE paper) with
        # raw inner product on mean-pooled, UN-normalised vectors. Normalising
        # changes its scores, so we keep the original setup for this model.
        "normalize": False,
    },
    "bge": {
        "label": "BGE-small-en-v1.5 (supervised)",
        "kind": "dense",
        "role": "strong dense",
        "model": "BAAI/bge-small-en-v1.5",
        # Official BGE v1.5 retrieval instruction for short queries -> passages.
        "query_prefix": "Represent this sentence for searching relevant passages: ",
        "passage_prefix": "",
        "normalize": True,                              # cosine similarity
    },
}

DENSE_MAX_SEQ_LEN = 512      # tokens per passage when encoding the corpus
DENSE_BATCH_SIZE = 32

# How many documents to retrieve per query (enough for Recall@100).
TOP_K = 100
