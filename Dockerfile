# Backend only. The frontend deploys separately to Vercel; see README.
FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Dependencies first so they cache independently of application code.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY api/ api/
COPY data/ data/
COPY alembic.ini ./

RUN uv sync --frozen --no-dev

# Render sets $PORT at runtime; it is not known at build time.
# --frozen --no-dev: uv run re-syncs on every invocation by default, which
# without these flags pulls dev-only packages (mypy, ruff) into the running
# container instead of using the image already built above.
CMD ["sh", "-c", "uv run --frozen --no-dev uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
