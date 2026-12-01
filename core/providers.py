"""
LLM providers + the on-disk cache.

One interface for every provider:

    provider.generate(prompt) -> (text, latency_ms)

Two implementations, both free hosted APIs:
    GeminiProvider  - Google Gemini via the google-genai SDK
    GroqProvider    - Groq's OpenAI-compatible endpoint via the openai SDK

Both retry with exponential backoff and keep a minimum delay between calls so
we stay inside free-tier rate limits. When the DAILY quota is used up they
raise QuotaExhausted so scripts can stop cleanly and resume tomorrow.

The cache (LLMCache) maps query_id -> {text, latency_ms, model, timestamp} in
    data/llm_cache/{provider}/{dataset}/{task}.json
and is ALWAYS checked before an API call, so every query is sent at most once.
"""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone

from dotenv import load_dotenv

from core.config import CACHE_DIR, ROOT

load_dotenv(ROOT / ".env")

# Model names can be overridden in .env without touching code.
PROVIDERS = {
    "gemini": {
        "label": "Gemini",
        "model": os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        "key_env": "GEMINI_API_KEY",
        # Our free key: 5 requests/min, 20/day -> one call every 13 s.
        "min_interval_s": float(os.getenv("GEMINI_MIN_INTERVAL_S", "13")),
    },
    "groq": {
        "label": "Groq",
        # Qwen3 is a "thinking" model; reasoning is switched off (see GroqProvider)
        # so all 128 output tokens go to the passage, like Gemini.
        "model": os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b"),
        "key_env": "GROQ_API_KEY",
        # ~13 calls/min: at 24/min the free tier started throttling (token-per-minute limit).
        "min_interval_s": float(os.getenv("GROQ_MIN_INTERVAL_S", "4.5")),
    },
}

TEMPERATURE = 0.0
MAX_OUTPUT_TOKENS = 128


class QuotaExhausted(RuntimeError):
    """Raised when the provider keeps refusing because a (daily) quota is used up."""


class ProviderUnavailable(RuntimeError):
    """Raised when there is no API key or the provider keeps failing."""


# ===================================================================== providers
class BaseProvider:
    name = "base"

    def __init__(self):
        cfg = PROVIDERS[self.name]
        self.model = cfg["model"]
        self.min_interval_s = cfg["min_interval_s"]
        self.api_key = os.getenv(cfg["key_env"], "").strip()
        self._last_call = 0.0

    @property
    def available(self) -> bool:
        return bool(self.api_key)

    def _call(self, prompt: str) -> str:            # implemented by subclasses
        raise NotImplementedError

    @staticmethod
    def _is_quota_error(err: Exception) -> bool:
        s = str(err).lower()
        return "429" in s or "quota" in s or "rate limit" in s or "resource_exhausted" in s

    def generate(self, prompt: str, max_retries: int = 5) -> tuple[str, float]:
        """Call the API once (with retries). Returns (text, latency_ms of the successful call)."""
        if not self.available:
            raise ProviderUnavailable(f"No {PROVIDERS[self.name]['key_env']} in .env")
        delay, quota_hits = 5.0, 0
        for _attempt in range(max_retries):
            # polite spacing between calls (free-tier RPM limits)
            wait = self.min_interval_s - (time.time() - self._last_call)
            if wait > 0:
                time.sleep(wait)
            self._last_call = time.time()
            try:
                t0 = time.perf_counter()
                text = self._call(prompt)
                return (text or "").strip(), (time.perf_counter() - t0) * 1000
            except Exception as err:                  # noqa: BLE001 - SDKs raise many types
                msg = str(err).lower()
                if "404" in msg or "does not exist" in msg or "not found" in msg:
                    # wrong model name / no access: retrying cannot help
                    raise ProviderUnavailable(f"{self.name}: {str(err)[:200]}") from err
                if self._is_quota_error(err):
                    quota_hits += 1
                    if "per day" in str(err).lower() or "perday" in str(err).lower() or quota_hits >= 3:
                        raise QuotaExhausted(str(err)[:300]) from err
                print(f"    {self.name}: {str(err)[:120]} -> retry in {delay:.0f}s")
                time.sleep(delay)
                delay *= 2                            # exponential backoff
        raise ProviderUnavailable(f"{self.name}: failed after {max_retries} attempts")


class GeminiProvider(BaseProvider):
    name = "gemini"

    def __init__(self):
        super().__init__()
        self._client = None

    def _call(self, prompt: str) -> str:
        from google import genai
        from google.genai import types
        if self._client is None:
            self._client = genai.Client(api_key=self.api_key)
        resp = self._client.models.generate_content(
            model=self.model, contents=prompt,
            config=types.GenerateContentConfig(temperature=TEMPERATURE,
                                               max_output_tokens=MAX_OUTPUT_TOKENS))
        return resp.text


class GroqProvider(BaseProvider):
    name = "groq"

    def __init__(self):
        super().__init__()
        self._client = None

    def _call(self, prompt: str) -> str:
        from openai import OpenAI
        if self._client is None:
            # max_retries=0: the SDK would otherwise silently wait + retry on rate limits,
            # and that waiting would be counted as LLM latency. Our own retry loop handles it.
            self._client = OpenAI(api_key=self.api_key, base_url="https://api.groq.com/openai/v1",
                                  max_retries=0)
        extra = {"reasoning_effort": "none"} if "qwen3" in self.model else {}
        resp = self._client.chat.completions.create(
            model=self.model, messages=[{"role": "user", "content": prompt}],
            temperature=TEMPERATURE, max_tokens=MAX_OUTPUT_TOKENS, extra_body=extra)
        return resp.choices[0].message.content


def get_provider(name: str) -> BaseProvider:
    return {"gemini": GeminiProvider, "groq": GroqProvider}[name]()


# ===================================================================== cache
class LLMCache:
    """JSON file per (provider, dataset, task). Small enough to keep in memory."""

    def __init__(self, provider: str, dataset: str, task: str):
        self.path = CACHE_DIR / provider / dataset / f"{task}.json"
        self.data: dict[str, dict] = {}
        if self.path.exists():
            self.data = json.loads(self.path.read_text(encoding="utf-8"))

    def get(self, key: str) -> dict | None:
        return self.data.get(key)

    def put(self, key: str, text: str, latency_ms: float, model: str) -> dict:
        entry = {"text": text, "latency_ms": round(latency_ms, 1), "model": model,
                 "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        self.data[key] = entry
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")           # write-then-rename: never a half file
        tmp.write_text(json.dumps(self.data, indent=1, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)
        return entry

    def __len__(self):
        return len(self.data)


def cached_generate(provider: BaseProvider, dataset: str, task: str, key: str,
                    prompt: str, cache: LLMCache | None = None) -> tuple[dict, bool]:
    """Return (cache entry, was_cached). Calls the API only on a cache miss."""
    cache = cache or LLMCache(provider.name, dataset, task)
    hit = cache.get(key)
    if hit is not None:
        return hit, True
    text, ms = provider.generate(prompt)
    return cache.put(key, text, ms, provider.model), False
