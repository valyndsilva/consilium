"""Postgres checkpointer for the graph, on the pooled connection.

Statement cache is disabled because Supabase's connection pooler operates in
transaction mode, which recycles the underlying server connection between
statements. A cached prepared statement can end up executed against a
different server connection than the one that prepared it, and the failure
this produces is intermittent and looks unrelated to the checkpointer.
"""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg import AsyncConnection
from psycopg.rows import DictRow, dict_row
from psycopg_pool import AsyncConnectionPool

_POOL_KWARGS = {
    "autocommit": True,
    "prepare_threshold": None,
    "row_factory": dict_row,
}


@asynccontextmanager
async def open_checkpointer() -> AsyncIterator[AsyncPostgresSaver]:
    database_url = os.environ["DATABASE_URL_POOLED"]
    pool: AsyncConnectionPool[AsyncConnection[DictRow]]
    async with AsyncConnectionPool(
        conninfo=database_url,
        kwargs=_POOL_KWARGS,
        open=False,
        connection_class=AsyncConnection[DictRow],
    ) as pool:
        checkpointer = AsyncPostgresSaver(pool)
        await checkpointer.setup()
        yield checkpointer
