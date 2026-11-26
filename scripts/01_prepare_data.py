"""
Step 01 - download SciFact and NFCorpus (official BEIR releases) and
preprocess them into data/<name>/.

Only the TEST split queries and qrels are kept (that is what we evaluate on).
Safe to re-run: files already downloaded / datasets already prepared are skipped.

    python scripts/01_prepare_data.py
"""
import csv
import json
import sys
import urllib.request
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # make `core` importable

from core.config import BEIR_FILES, DATASETS, RAW_DIR
from core.datasets import dataset_dir, make_split


def download(name: str) -> dict[str, Path]:
    """Download the three BEIR files for one dataset into data/raw/<name>/ (once)."""
    out_dir = RAW_DIR / name
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {}
    for part, url_tpl in BEIR_FILES.items():
        url = url_tpl.format(name=name)
        path = out_dir / url.rsplit("/", 1)[-1]
        if not path.exists():
            print(f"  downloading {url}")
            tmp = path.with_suffix(path.suffix + ".part")
            urllib.request.urlretrieve(url, tmp)
            tmp.rename(path)                            # only complete files get the real name
        paths[part] = path
    return paths


def prepare(name: str) -> None:
    out = dataset_dir(name)
    if (out / "split.json").exists():
        print(f"[{name}] already prepared, skipping")
        return
    raw = download(name)
    out.mkdir(parents=True, exist_ok=True)

    # --- test qrels (BEIR format: header row, then query-id, corpus-id, score)
    qrels = []
    with open(raw["qrels"], encoding="utf-8") as f:
        reader = csv.reader(f, delimiter="\t")
        next(reader)                                    # skip header
        for qid, did, rel in reader:
            qrels.append((qid, did, int(rel)))
    test_qids = {q for q, _, _ in qrels}
    with open(out / "qrels.tsv", "w", encoding="utf-8") as f:
        for qid, did, rel in qrels:
            f.write(f"{qid}\t{did}\t{rel}\n")

    # --- queries: keep only those that have test judgments
    queries = pd.read_parquet(raw["queries"])
    queries = queries[queries["_id"].isin(test_qids)]
    with open(out / "queries.jsonl", "w", encoding="utf-8") as f:
        for qid, text in zip(queries["_id"], queries["text"]):
            f.write(json.dumps({"_id": qid, "text": text}) + "\n")

    # --- corpus: keep id, title, text only
    corpus = pd.read_parquet(raw["corpus"]).fillna("")
    with open(out / "corpus.jsonl", "w", encoding="utf-8") as f:
        for did, title, text in zip(corpus["_id"], corpus["title"], corpus["text"]):
            f.write(json.dumps({"_id": did, "title": title, "text": text}) + "\n")

    # --- router dev/test split (fixed seed)
    split = make_split(sorted(test_qids))
    with open(out / "split.json", "w", encoding="utf-8") as f:
        json.dump(split, f, indent=1)

    print(f"[{name}] docs={len(corpus)}  test queries={len(queries)}  qrels={len(qrels)}  "
          f"router split: dev={len(split['dev'])} test={len(split['test'])}")
    missing = test_qids - set(queries["_id"])
    if missing:
        print(f"  WARNING: {len(missing)} judged queries have no text")


if __name__ == "__main__":
    for ds in DATASETS:
        prepare(ds)
