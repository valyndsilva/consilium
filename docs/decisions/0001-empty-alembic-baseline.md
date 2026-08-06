# Introduce Alembic with an empty baseline

## Context

PLAN.md's phase 3 calls for introducing Alembic "now that the schema has
stopped moving" and generating one baseline migration covering everything as
it stands. Phases 0 to 2 defined no SQLAlchemy models: `ConsultState` is a
Pydantic model that LangGraph's `AsyncPostgresSaver` serialises whole into
its own checkpoint tables via `checkpointer.setup()`, and `data/` is static,
committed reference data, never persisted to Postgres.

## Decision

Set up Alembic now regardless, with a genuinely empty baseline migration
(`upgrade()` and `downgrade()` are both no-ops). `env.py` reads
`DATABASE_URL_DIRECT` from the environment, per CLAUDE.md's split between
Alembic's direct connection and the application's pooled one.

## Why

The alternative was waiting until phase 5, when a `ConsultRecord` table
becomes a real candidate (for listing and querying consults outside
LangGraph's blob-based checkpoint storage, needed for the sign-off gate).
Introducing that model now, only to justify Alembic's presence, would be
scaffolding ahead of an actual need.

Setting up the tooling and migration history now, with nothing in it, costs
nothing and means the first real model in phase 5 is a normal `alembic
revision --autogenerate` against an already-working setup, not a first-time
Alembic integration bolted on under time pressure.

## What breaks without it

Nothing breaks today. Deferred entirely, phase 5 would need to introduce
Alembic and its first model in the same change, conflating "add migration
tooling" with "add a schema," which is harder to review and harder to get
right under the same acceptance test.
