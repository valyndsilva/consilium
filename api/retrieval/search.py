"""Guideline retrieval: a tool the advocate calls, not an agent.

Embeds the live query with input_type="query" (Voyage's asymmetric retrieval
mode, paired with input_type="document" used when the corpus was embedded in
api/retrieval/embeddings.py) and ranks the specialty's guideline excerpts by
cosine distance.
"""

import asyncio

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.db.models import GuidelineEmbedding

VOYAGE_EMBEDDINGS_URL = "https://api.voyageai.com/v1/embeddings"
MODEL_NAME = "voyage-4-lite"

# Advocates fan out concurrently (api/graph/nodes/advocates.py), so a regimen
# with several specialties fires that many embedding calls at once and
# routinely trips Voyage's free-tier rate limit. 429 is transient, so retry
# with backoff instead of letting one advocate degrade for a limit that
# clears within seconds. Bounded to stay well inside the advocate's 20s
# per-agent timeout.
MAX_RATE_LIMIT_RETRIES = 3
BACKOFF_SECONDS = [1.0, 2.0, 4.0]


async def embed_query(query: str, api_key: str) -> list[float]:
    async with httpx.AsyncClient() as client:
        for attempt in range(MAX_RATE_LIMIT_RETRIES + 1):
            response = await client.post(
                VOYAGE_EMBEDDINGS_URL,
                headers={"Authorization": f"Bearer {api_key}"},
                json={"input": [query], "model": MODEL_NAME, "input_type": "query"},
                timeout=30,
            )
            if response.status_code != 429 or attempt == MAX_RATE_LIMIT_RETRIES:
                break
            retry_after = response.headers.get("retry-after")
            delay = float(retry_after) if retry_after else BACKOFF_SECONDS[attempt]
            await asyncio.sleep(delay)
    response.raise_for_status()
    return response.json()["data"][0]["embedding"]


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
