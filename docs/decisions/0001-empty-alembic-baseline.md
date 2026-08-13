# Introduce Alembic with an empty baseline

## Context

Alembic needed introducing once the schema stopped moving, with one baseline
migration covering everything as it stood. At this point no SQLAlchemy
models existed yet: `ConsultState` is a Pydantic model that LangGraph's
`AsyncPostgresSaver` serialises whole into its own checkpoint tables via
`checkpointer.setup()`, and `data/` is static, committed reference data,
never persisted to Postgres.

## Decision

Set up Alembic now regardless, with a genuinely empty baseline migration
(`upgrade()` and `downgrade()` are both no-ops). `env.py` reads
`DATABASE_URL_DIRECT` from the environment, per CLAUDE.md's split between
Alembic's direct connection and the application's pooled one.

## Why

The alternative was waiting until a `ConsultRecord` table became a real
candidate (for listing and querying consults outside LangGraph's blob-based
checkpoint storage, needed for the sign-off gate). Introducing that model
now, only to justify Alembic's presence, would be scaffolding ahead of an
actual need.

Setting up the tooling and migration history now, with nothing in it, costs
nothing and means the first real model, added later, is a normal `alembic
revision --autogenerate` against an already-working setup, not a first-time
Alembic integration bolted on under time pressure.

## What breaks without it

Nothing broke at the time. Deferred entirely, introducing `ConsultRecord`
later would have meant setting up Alembic and adding its first model in the
same change, conflating "add migration tooling" with "add a schema," harder
to review and harder to get right under the same acceptance test.
