"""SQLAlchemy models, migrated with Alembic against the empty baseline."""

from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# voyage-4-lite's default output dimension.
EMBEDDING_DIM = 1024


class Base(DeclarativeBase):
    pass


class GuidelineEmbedding(Base):
    """The retrieval corpus, embedded for vector search."""

    __tablename__ = "guideline_embeddings"

    id: Mapped[str] = mapped_column(primary_key=True)
    specialty: Mapped[str]
    topic: Mapped[str]
    text: Mapped[str]
    source_citation: Mapped[str]
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIM))


class ConsultRecord(Base):
    """One row per submitted consult, fixture or clinician-entered alike.

    LangGraph's checkpointer holds the full state blob keyed by consult_id;
    this table exists only so consults can be listed and looked up without
    deserialising every checkpoint to find them.
    """

    __tablename__ = "consult_records"

    id: Mapped[str] = mapped_column(primary_key=True)
    status: Mapped[str]
    created_at: Mapped[datetime]
    # Null only on rows older than owner tokens, which no token can match.
    owner_token_hash: Mapped[str | None] = mapped_column(index=True)
