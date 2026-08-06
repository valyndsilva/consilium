"""Guideline retrieval: a tool the advocate calls, not an agent.

Embeds the live query with input_type="query" (Voyage's asymmetric retrieval
mode, paired with input_type="document" used when the corpus was embedded in
api/retrieval/embeddings.py) and ranks the specialty's guideline excerpts by
cosine distance.
"""

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.db.models import GuidelineEmbedding

VOYAGE_EMBEDDINGS_URL = "https://api.voyageai.com/v1/embeddings"
MODEL_NAME = "voyage-4-lite"


async def embed_query(query: str, api_key: str) -> list[float]:
    async with httpx.AsyncClient() as client:
        response = await client.post(
            VOYAGE_EMBEDDINGS_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            json={"input": [query], "model": MODEL_NAME, "input_type": "query"},
            timeout=30,
        )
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
