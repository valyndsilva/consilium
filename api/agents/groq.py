"""Thin async client for Groq's chat completions API, structured output only.

No LLM in this codebase ever produces a bare string: every call here is
constrained by a JSON schema, so what comes back is already the shape the
caller asked for.

Set GROQ_CACHE_DIR to cache responses to disk, keyed on (system, user,
schema, model). Unset in production: a stale cached response would be wrong.
It exists purely so re-running a fixture during development, after a change
unrelated to prompts, does not re-spend a real call.
"""

import asyncio
import hashlib
import json
import os
import random
from pathlib import Path
from typing import Any

import httpx
from langsmith import traceable

from api.ai_budget import provider_call
from api.ai_pricing import NANO_USD_PER_USD, cost_nano_usd

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"

# Structured output (strict json_schema) is only supported by a subset of
# Groq's hosted models; llama-3.1-8b-instant and llama-3.3-70b-versatile are
# not among them, confirmed against the live API.
FAST_MODEL = "openai/gpt-oss-20b"
STRONG_MODEL = "openai/gpt-oss-120b"

# Includes reasoning tokens. The longest completion recorded from the live
# demo was 1,479. Without a cap either model may write 65,536 tokens, and that
# is what every call would have to reserve from the budget.
MAX_COMPLETION_TOKENS = 4096

# Agents fan out or run back-to-back (advocates concurrently, eval harness
# sequentially), so free-tier rate limits are routinely hit. Retry with
# backoff and jitter, plus a semaphore capping in-flight requests: without
# it, concurrent advocates retry on the same fixed schedule and collide with
# each other again on the retry attempt, not just the first one. Same
# pattern as api/retrieval/search.py's embed_query.
MAX_RATE_LIMIT_RETRIES = 3
BACKOFF_SECONDS = [1.0, 2.0, 4.0]
_CONCURRENT_REQUESTS = asyncio.Semaphore(2)


class GroqCompletion:
    def __init__(
        self, content: dict[str, Any], prompt_tokens: int, completion_tokens: int, model: str
    ) -> None:
        self.content = content
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens
        self.cost_usd = cost_nano_usd(model, prompt_tokens, completion_tokens) / NANO_USD_PER_USD


def _cache_path(cache_dir: str, system: str, user: str, schema_name: str, model: str) -> Path:
    key = hashlib.sha256(f"{system}|{user}|{schema_name}|{model}".encode()).hexdigest()
    return Path(cache_dir) / f"{key}.json"


@traceable(run_type="llm", name="groq.complete_json")
async def complete_json(
    system: str,
    user: str,
    schema: dict[str, Any],
    schema_name: str,
    api_key: str,
    model: str = FAST_MODEL,
    timeout: float = 20.0,
) -> GroqCompletion:
    cache_dir = os.environ.get("GROQ_CACHE_DIR")
    cache_file = _cache_path(cache_dir, system, user, schema_name, model) if cache_dir else None
    if cache_file is not None and cache_file.exists():
        cached = json.loads(cache_file.read_text())
        return GroqCompletion(**cached, model=model)

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "max_completion_tokens": MAX_COMPLETION_TOKENS,
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": schema_name, "strict": True, "schema": schema},
        },
    }
    async with _CONCURRENT_REQUESTS, httpx.AsyncClient(timeout=timeout) as client:
        for attempt in range(MAX_RATE_LIMIT_RETRIES + 1):
            async with provider_call(
                "groq", model, schema_name, payload, MAX_COMPLETION_TOKENS
            ) as call:
                response = await client.post(
                    GROQ_CHAT_URL, headers={"Authorization": f"Bearer {api_key}"}, json=payload
                )
                if response.status_code == 200:
                    usage = response.json()["usage"]
                    call.record_usage(usage["prompt_tokens"], usage["completion_tokens"])
            if response.status_code != 429 or attempt == MAX_RATE_LIMIT_RETRIES:
                break
            retry_after = response.headers.get("retry-after")
            delay = float(retry_after) if retry_after else BACKOFF_SECONDS[attempt] + random.uniform(0, 0.5)
            await asyncio.sleep(delay)
    response.raise_for_status()
    body = response.json()
    content = json.loads(body["choices"][0]["message"]["content"])
    completion = GroqCompletion(
        content=content,
        prompt_tokens=usage["prompt_tokens"],
        completion_tokens=usage["completion_tokens"],
        model=model,
    )

    if cache_file is not None:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps({
            "content": completion.content,
            "prompt_tokens": completion.prompt_tokens,
            "completion_tokens": completion.completion_tokens,
        }))

    return completion
