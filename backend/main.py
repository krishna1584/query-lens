"""
QueryLens API (FastAPI).

Loads every index and embedding ONCE at startup, then serves:

    GET  /api/health                  status + which LLM providers have keys
    GET  /api/datasets                datasets, sizes, retrievers, strategies
    GET  /api/examples?dataset=...    hand-picked test queries (helped / hurt)
    POST /api/search                  run strategies side by side for one query
    GET  /api/results                 the precomputed results/ JSON files
    GET  /api/results/per_query       per-query metrics (large)

Dataset queries use the LLM cache (works offline). Free-typed queries call the
LLM live once and are cached in data/llm_cache/{provider}/live/.

Run from the project root:
    uvicorn backend.main:app --port 8000
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from core.config import DATASETS, RESULTS_DIR, RETRIEVERS, TOP_K
from core.datasets import load_corpus, load_qrels, load_queries
from core.metrics import per_query
from core.providers import PROVIDERS, LLMCache, ProviderUnavailable, QuotaExhausted, get_provider
from core.reformulate.prompts import TASK_FOR_STRATEGY, build_prompt
from core.reformulate.router import route
from core.reformulate.strategies import STRATEGIES, run_strategy, valid_strategies
from core.retrievers import get_retriever

app = FastAPI(title="QueryLens API")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["*"], allow_headers=["*"])

# ------------------------------------------------------------------ startup state
# QUERYLENS_OFFLINE=1 -> never call an LLM API (cache only). Used by the static
# export (scripts/06) and recommended for any public deployment.
OFFLINE = os.getenv("QUERYLENS_OFFLINE", "0") == "1"
STATE: dict = {}
_lock = threading.Lock()          # encoders / indexes are not guaranteed thread-safe


@app.on_event("startup")
def load_everything():
    print("Loading indexes and embeddings ...")
    STATE["retrievers"] = {ds: {k: get_retriever(ds, k) for k in RETRIEVERS} for ds in DATASETS}
    STATE["providers"] = {p: get_provider(p) for p in PROVIDERS}
    STATE["caches"] = {}
    try:
        from core.reformulate.router import load_labels
        STATE["labels"] = load_labels()
    except FileNotFoundError:
        STATE["labels"] = None
    print("Ready.")


def cache_for(provider: str, dataset: str, task: str) -> LLMCache:
    key = (provider, dataset, task)
    if key not in STATE["caches"]:
        STATE["caches"][key] = LLMCache(provider, dataset, task)
    return STATE["caches"][key]


def get_llm_output(provider: str, dataset: str, task: str, query: str, query_id: str | None):
    """Cached LLM output for a dataset query; otherwise live call (cached under 'live').

    Returns (entry or None, source, error message or None).
    """
    if query_id:
        hit = cache_for(provider, dataset, task).get(query_id)
        if hit:
            return hit, "cache", None
    live_key = hashlib.sha1(f"{dataset}|{query.strip().lower()}".encode()).hexdigest()[:16]
    live = cache_for(provider, "live", task)
    if live.get(live_key):
        return live.get(live_key), "cache", None
    prov = STATE["providers"][provider]
    if OFFLINE:
        if query_id:
            return None, None, f"No cached {provider} output for this query (live LLM calls are off)"
        return None, None, "Live LLM calls are off in this version; pick an example query"
    if not prov.available:
        return None, None, f"No {provider} API key configured (offline mode)"
    try:
        text, ms = prov.generate(build_prompt(task, query, dataset), max_retries=2)
        return live.put(live_key, text, ms, prov.model), "live", None
    except (QuotaExhausted, ProviderUnavailable) as err:
        return None, None, f"{provider} unavailable: {str(err)[:150]}"


# ------------------------------------------------------------------ endpoints
@app.get("/api/health")
def health():
    return {"status": "ok",
            "providers": {p: {"available": prov.available and not OFFLINE, "model": prov.model}
                          for p, prov in STATE.get("providers", {}).items()},
            "results_available": (RESULTS_DIR / "main_table.json").exists()}


@app.get("/api/datasets")
def datasets():
    return {
        "datasets": [{"key": ds, **meta, "docs": len(load_corpus(ds)), "queries": len(load_queries(ds))}
                     for ds, meta in DATASETS.items()],
        "retrievers": [{"key": k, "label": c["label"], "kind": c["kind"], "role": c["role"],
                        "model": c.get("model"),
                        "strategies": valid_strategies(c["kind"]) + ["router"]}
                       for k, c in RETRIEVERS.items()],
        "strategies": [{"key": k, **v} for k, v in STRATEGIES.items()]
                      + [{"key": "router", "label": "Router (our framework)", "llm": True, "sparse_only": False}],
        "providers": [{"key": p, "label": c["label"], "model": c["model"]} for p, c in PROVIDERS.items()],
    }


@app.get("/api/examples")
def examples(dataset: str = "scifact"):
    if dataset not in DATASETS:
        raise HTTPException(404, "unknown dataset")
    path = RESULTS_DIR / "examples.json"
    picked = json.loads(path.read_text())[dataset] if path.exists() else []
    if not picked:                                    # before experiments ran: first 10 queries
        picked = [{"query_id": q, "text": t, "kind": "sample"} for q, t in list(load_queries(dataset).items())[:10]]
    return picked


class SearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    query_id: str | None = None
    dataset: str = "scifact"
    retriever: str = "bm25"
    strategies: list[str] = ["none"]
    provider: str = "gemini"
    k: int = Field(default=10, ge=1, le=50)


def _snippet(text: str, n: int = 260) -> str:
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0] + " ..."


def _one_strategy(req: SearchRequest, strategy: str, retriever) -> dict:
    out = {"strategy": strategy, "label": STRATEGIES.get(strategy, {}).get("label", "Router (our framework)"),
           "error": None, "router": None, "llm": None}
    effective = strategy
    entry = None

    if strategy == "router":
        if STATE["labels"] is None:
            out["error"] = "Run scripts/02 first (router needs dev-split baselines)"
            return out
        plan = route(req.dataset, req.retriever, req.query, STATE["labels"], 0, True)
        llm_ok, llm_ms = True, None
        if plan.planned != "none":
            task = TASK_FOR_STRATEGY[plan.planned]
            entry, source, err = get_llm_output(req.provider, req.dataset, task, req.query, req.query_id)
            llm_ok, llm_ms = entry is not None, (entry or {}).get("latency_ms")
            if entry:
                out["llm"] = {"source": source, "model": entry["model"]}
        decision = route(req.dataset, req.retriever, req.query, STATE["labels"], llm_ms, llm_ok)
        effective = decision.strategy
        out["router"] = {"chosen": decision.strategy, "planned": decision.planned, "label": decision.label,
                         "reasons": decision.reasons, "steps": decision.steps}
    elif STRATEGIES[strategy]["llm"]:
        entry, source, err = get_llm_output(req.provider, req.dataset, TASK_FOR_STRATEGY[strategy],
                                            req.query, req.query_id)
        if entry is None:
            out["error"] = err
            return out
        out["llm"] = {"source": source, "model": entry["model"]}

    llm_text = entry["text"] if (entry and STRATEGIES[effective]["llm"]) else None
    llm_ms = entry["latency_ms"] if (entry and STRATEGIES[effective]["llm"]) else 0.0
    with _lock:
        run = run_strategy(effective, retriever, req.query, llm_text, llm_ms, TOP_K)

    qrels = load_qrels(req.dataset).get(req.query_id) if req.query_id else None
    corpus = load_corpus(req.dataset)
    out.update({
        "effective_strategy": effective,
        "text": run.text,
        "added_terms": run.added_terms,
        "notes": run.notes,
        "latency": {"llm_ms": run.llm_ms, "search_ms": run.search_ms},
        "metrics": per_query({req.query_id: run.hits}, {req.query_id: qrels})[req.query_id] if qrels else None,
        "results": [{"rank": i + 1, "doc_id": d, "title": corpus[d]["title"],
                     "snippet": _snippet(corpus[d]["text"]), "score": s,
                     "is_relevant": (qrels.get(d, 0) > 0) if qrels else None}
                    for i, (d, s) in enumerate(run.hits[: req.k])],
        "n_relevant": sum(1 for v in qrels.values() if v > 0) if qrels else None,
    })
    return out


@app.post("/api/search")
def search(req: SearchRequest):
    if req.dataset not in DATASETS or req.retriever not in RETRIEVERS or req.provider not in PROVIDERS:
        raise HTTPException(400, "unknown dataset / retriever / provider")
    if req.query_id and req.query_id not in load_queries(req.dataset):
        req.query_id = None
    retriever = STATE["retrievers"][req.dataset][req.retriever]
    allowed = valid_strategies(RETRIEVERS[req.retriever]["kind"]) + ["router"]
    return {"query": req.query, "query_id": req.query_id,
            "columns": [_one_strategy(req, s, retriever) if s in allowed else
                        {"strategy": s, "label": STRATEGIES.get(s, {}).get("label", s),
                         "error": f"{s} is not available for {req.retriever}"}
                        for s in req.strategies]}


RESULT_FILES = ["main_table", "router", "correlation", "claims", "examples", "literature",
                "run_info", "baselines", "provider_comparison"]


@app.get("/api/results")
def results():
    out = {}
    for name in RESULT_FILES:
        p = RESULTS_DIR / f"{name}.json"
        out[name] = json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    return out


@app.get("/api/results/per_query")
def results_per_query():
    p = RESULTS_DIR / "per_query.json"
    if not p.exists():
        raise HTTPException(404, "run scripts/04 first")
    return json.loads(p.read_text(encoding="utf-8"))
