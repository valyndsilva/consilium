"""Guideline retrieval: a tool the advocate calls, not an agent.

Embeds the live query with input_type="query" (Voyage's asymmetric retrieval
mode, paired with input_type="document" used when the corpus was embedded in
api/retrieval/embeddings.py) and ranks the specialty's guideline excerpts by
cosine distance.

Set VOYAGE_CACHE_DIR to cache embeddings to disk, keyed on the query text.
Unset in production: a stale cached embedding would silently skip retrieval
of newly added guideline excerpts. It exists purely so re-running a fixture
during development does not re-spend a real call, mirroring GROQ_CACHE_DIR
in api/agents/groq.py.
"""

import asyncio
import hashlib
import json
import os
import random
from pathlib import Path

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.ai_budget import provider_call
from api.db.models import GuidelineEmbedding

VOYAGE_EMBEDDINGS_URL = "https://api.voyageai.com/v1/embeddings"
MODEL_NAME = "voyage-4-lite"

# Advocates fan out concurrently (api/graph/nodes/advocates.py), so a regimen
# with several specialties fires that many embedding calls at once and
# routinely trips Voyage's free-tier rate limit. Retry-with-backoff alone
# was not enough: every concurrent advocate follows the same fixed backoff
# schedule, so they retry in lockstep and collide with each other again on
# the retry attempt, not just the first one. A semaphore caps how many
# requests are in flight at once, addressing the burst at its source; jitter
# on the backoff stops the survivors from retrying in lockstep either.
# Bounded to stay well inside the advocate's 20s per-agent timeout.
MAX_RATE_LIMIT_RETRIES = 3
BACKOFF_SECONDS = [1.0, 2.0, 4.0]
_CONCURRENT_REQUESTS = asyncio.Semaphore(2)


def _cache_path(cache_dir: str, query: str) -> Path:
    key = hashlib.sha256(f"{query}|{MODEL_NAME}".encode()).hexdigest()
    return Path(cache_dir) / f"{key}.json"


async def request_embeddings(
    client: httpx.AsyncClient, texts: list[str], input_type: str, api_key: str
) -> httpx.Response:
    payload = {"input": texts, "model": MODEL_NAME, "input_type": input_type}
    async with provider_call("voyage", MODEL_NAME, f"embed_{input_type}", payload) as call:
        response = await client.post(
            VOYAGE_EMBEDDINGS_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            json=payload,
            timeout=30,
        )
        if response.status_code == 200:
            call.record_usage(response.json()["usage"]["total_tokens"], 0)
    return response


async def embed_query(query: str, api_key: str) -> list[float]:
    cache_dir = os.environ.get("VOYAGE_CACHE_DIR")
    cache_file = _cache_path(cache_dir, query) if cache_dir else None
    if cache_file is not None and cache_file.exists():
        return list(json.loads(cache_file.read_text()))

    async with _CONCURRENT_REQUESTS, httpx.AsyncClient() as client:
        for attempt in range(MAX_RATE_LIMIT_RETRIES + 1):
            response = await request_embeddings(client, [query], "query", api_key)
            if response.status_code != 429 or attempt == MAX_RATE_LIMIT_RETRIES:
                break
            retry_after = response.headers.get("retry-after")
            delay = float(retry_after) if retry_after else BACKOFF_SECONDS[attempt] + random.uniform(0, 0.5)
            await asyncio.sleep(delay)
    response.raise_for_status()
    embedding = response.json()["data"][0]["embedding"]

    if cache_file is not None:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(embedding))

    return list(embedding)


async def search_guidelines(
    query: str,
    specialty: str,
    api_key: str,
    session: AsyncSession,
    top_k: int = 3,
) -> list[GuidelineEmbedding]:
    query_vector = await embed_query(query, api_key)
    stmt = (
        select(GuidelineEmbedding)
        .where(GuidelineEmbedding.specialty == specialty)
        .order_by(GuidelineEmbedding.embedding.cosine_distance(query_vector))
        .limit(top_k)
    )
    result = await session.scalars(stmt)
    return list(result)
