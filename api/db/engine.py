"""Async engine for the application's own tables, on the pooled connection."""

import os

from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine


def pooled_engine() -> AsyncEngine:
    # Transaction-mode pooler recycles the backend server connection between
    # statements; a client-side cached prepared statement can end up
    # executed against a different server connection than the one that
    # prepared it. Same gotcha as api/db/checkpointer.py, same fix.
    database_url = os.environ["DATABASE_URL_POOLED"]
    return create_async_engine(
        database_url.replace("postgresql://", "postgresql+psycopg://", 1),
        connect_args={"prepare_threshold": None},
    )
