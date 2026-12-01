"""
Step 06 - export a static copy of the API for hosting without a backend
(e.g. the frontend alone on Vercel).

Runs the real backend code in OFFLINE mode (it never calls an LLM API) and
saves its answers as JSON files under frontend/public/static-api/:

    results.json                                      = GET /api/results
    health.json                                       = GET /api/health (marked static)
    examples/<dataset>.json                           = GET /api/examples?dataset=...
    search/<dataset>/<retriever>/<provider>/<qid>.json = POST /api/search for one
                                                        example query, ALL strategies

The frontend uses these files automatically when no backend is reachable.
Re-run this after scripts/04 whenever results change.

    python scripts/06_export_static.py
"""
import json
import os
import shutil
import sys
from pathlib import Path

os.environ["QUERYLENS_OFFLINE"] = "1"        # must be set before the backend is imported
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.config import DATASETS, RETRIEVERS, ROOT
from core.providers import PROVIDERS
from core.reformulate.strategies import valid_strategies

import backend.main as api                   # noqa: E402  (needs the env var above)

OUT = ROOT / "frontend" / "public" / "static-api"


def write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)                   # start clean so removed examples do not linger
    api.load_everything()

    write(OUT / "results.json", api.results())
    health = api.health()
    health["static"] = True                  # tells the frontend it is the static version
    write(OUT / "health.json", health)

    n = 0
    for ds in DATASETS:
        examples = api.examples(ds)
        write(OUT / "examples" / f"{ds}.json", examples)
        for ex in examples:
            for ret, cfg in RETRIEVERS.items():
                strategies = valid_strategies(cfg["kind"]) + ["router"]
                for prov in PROVIDERS:
                    req = api.SearchRequest(query=ex["text"], query_id=ex["query_id"], dataset=ds,
                                            retriever=ret, strategies=strategies, provider=prov, k=10)
                    write(OUT / "search" / ds / ret / prov / f"{ex['query_id']}.json", api.search(req))
                    n += 1
        print(f"[{ds}] {len(examples)} example queries exported")

    size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
    print(f"{n} search responses + results -> {OUT}  ({size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
