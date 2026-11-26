"""
Dataset loading.

Layout produced by scripts/01_prepare_data.py, for each dataset:

    data/<name>/corpus.jsonl    {"_id", "title", "text"} per line
    data/<name>/queries.jsonl   test-split queries only: {"_id", "text"}
    data/<name>/qrels.tsv       query-id <TAB> doc-id <TAB> relevance (test split)
    data/<name>/split.json      {"dev": [...qids], "test": [...qids]} for the router

All loaders return plain dicts so they are easy to inspect and debug.
"""
from __future__ import annotations

import json
import random
from functools import lru_cache

from core.config import DATA_DIR, DEV_FRACTION, SPLIT_SEED


def dataset_dir(name: str):
    return DATA_DIR / name


def _read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


@lru_cache(maxsize=None)
def load_corpus(name: str) -> dict[str, dict]:
    """doc_id -> {"title": str, "text": str}"""
    rows = _read_jsonl(dataset_dir(name) / "corpus.jsonl")
    return {r["_id"]: {"title": r.get("title", ""), "text": r.get("text", "")} for r in rows}


@lru_cache(maxsize=None)
def load_queries(name: str) -> dict[str, str]:
    """query_id -> query text (test split only)"""
    rows = _read_jsonl(dataset_dir(name) / "queries.jsonl")
    return {r["_id"]: r["text"] for r in rows}


@lru_cache(maxsize=None)
def load_qrels(name: str) -> dict[str, dict[str, int]]:
    """query_id -> {doc_id: relevance}. Relevance > 0 means relevant."""
    qrels: dict[str, dict[str, int]] = {}
    with open(dataset_dir(name) / "qrels.tsv", encoding="utf-8") as f:
        for line in f:
            qid, did, rel = line.rstrip("\n").split("\t")
            qrels.setdefault(qid, {})[did] = int(rel)
    return qrels


def doc_text(doc: dict) -> str:
    """The text we index for a document: title + abstract (BEIR convention)."""
    return f"{doc['title']} {doc['text']}".strip()


def make_split(query_ids: list[str]) -> dict[str, list[str]]:
    """Deterministic dev/test split of the query ids (seeded, sorted first)."""
    ids = sorted(query_ids)
    rng = random.Random(SPLIT_SEED)
    rng.shuffle(ids)
    n_dev = round(len(ids) * DEV_FRACTION)
    return {"dev": sorted(ids[:n_dev]), "test": sorted(ids[n_dev:])}


@lru_cache(maxsize=None)
def load_split(name: str) -> dict[str, list[str]]:
    with open(dataset_dir(name) / "split.json", encoding="utf-8") as f:
        return json.load(f)
