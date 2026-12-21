"""SQLAlchemy models, migrated with Alembic against the empty baseline."""

from datetime import date, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import BigInteger, DateTime, func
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


class AiBudgetPeriod(Base):
    """Running AI usage totals for one UTC day ("day:2026-12-21") or month
    ("month:2026-12"). Written only by the database functions ai_budget_reserve
    and ai_budget_settle, which hold the row locks that keep it correct."""

    __tablename__ = "ai_budget_periods"

    period: Mapped[str] = mapped_column(primary_key=True)
    runs: Mapped[int] = mapped_column(server_default="0")
    calls: Mapped[int] = mapped_column(server_default="0")
    cost_nano_usd: Mapped[int] = mapped_column(BigInteger, server_default="0")


class AiCallEntry(Base):
    """Append-only. Each AI request adds a "reserved" row before it is sent
    and an "outcome" row after; the outcome's cost is the correction to the
    reservation. Holds no consult id or content, so deleting a consultation
    has nothing to remove here."""

    __tablename__ = "ai_call_entries"

    call_id: Mapped[str] = mapped_column(primary_key=True)
    phase: Mapped[str] = mapped_column(primary_key=True)
    outcome: Mapped[str | None]
    provider: Mapped[str]
    model: Mapped[str]
    purpose: Mapped[str]
    usage_day: Mapped[date] = mapped_column(index=True)
    cost_nano_usd: Mapped[int] = mapped_column(BigInteger)
    input_tokens: Mapped[int | None]
    output_tokens: Mapped[int | None]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
