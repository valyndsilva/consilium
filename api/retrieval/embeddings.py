"""Embeds the guideline corpus into pgvector via the Voyage AI API. Run once
to populate guideline_embeddings; never called at request time.

Usage: uv run python -m api.retrieval.embeddings
"""

import logging

import httpx
from sqlalchemy import create_engine, delete
from sqlalchemy.orm import Session

from api.db.models import GuidelineEmbedding
from data.guidelines import GUIDELINE_EXCERPTS

logger = logging.getLogger(__name__)

VOYAGE_EMBEDDINGS_URL = "https://api.voyageai.com/v1/embeddings"
MODEL_NAME = "voyage-4-lite"


def embed_texts(texts: list[str], api_key: str, input_type: str) -> list[list[float]]:
    response = httpx.post(
        VOYAGE_EMBEDDINGS_URL,
        headers={"Authorization": f"Bearer {api_key}"},
        json={"input": texts, "model": MODEL_NAME, "input_type": input_type},
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()["data"]
    return [row["embedding"] for row in data]


def embed_corpus(database_url: str, voyage_api_key: str) -> None:
    texts = [excerpt.text for excerpt in GUIDELINE_EXCERPTS]
    vectors = embed_texts(texts, voyage_api_key, input_type="document")

    engine = create_engine(database_url.replace("postgresql://", "postgresql+psycopg://", 1))
    with Session(engine) as session:
        session.execute(delete(GuidelineEmbedding))
        for excerpt, vector in zip(GUIDELINE_EXCERPTS, vectors, strict=True):
            session.add(
                GuidelineEmbedding(
                    id=excerpt.id,
                    specialty=excerpt.specialty,
                    topic=excerpt.topic,
                    text=excerpt.text,
                    source_citation=excerpt.source_citation,
                    embedding=vector,
                )
            )
        session.commit()
    logger.info("embedded %d guideline excerpts", len(GUIDELINE_EXCERPTS))


if __name__ == "__main__":
    import os

    from dotenv import load_dotenv

    logging.basicConfig(level=logging.INFO)
    load_dotenv()
    embed_corpus(os.environ["DATABASE_URL_DIRECT"], os.environ["VOYAGE_AI_API_KEY"])
