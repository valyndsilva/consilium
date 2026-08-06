"""SQLAlchemy models. The first is GuidelineEmbedding, phase 4's retrieval
corpus. Migrated with Alembic against the empty baseline from phase 3."""

from pgvector.sqlalchemy import Vector
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# voyage-3.5-lite's default output dimension.
EMBEDDING_DIM = 1024


class Base(DeclarativeBase):
    pass


class GuidelineEmbedding(Base):
    __tablename__ = "guideline_embeddings"

    id: Mapped[str] = mapped_column(primary_key=True)
    specialty: Mapped[str]
    topic: Mapped[str]
    text: Mapped[str]
    source_citation: Mapped[str]
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIM))
