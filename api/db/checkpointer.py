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
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from psycopg import AsyncConnection
from psycopg.rows import DictRow, dict_row
from psycopg_pool import AsyncConnectionPool

from api.graph import state as state_models

_POOL_KWARGS = {
    "autocommit": True,
    "prepare_threshold": None,
    "row_factory": dict_row,
}

# Every Pydantic model that appears as a ConsultState field type, explicitly
# allowlisted for msgpack deserialisation. Without this, LangGraph logs a
# deprecation warning now and will refuse to deserialise checkpointed state
# in a future version, silently breaking resumability.
_ALLOWED_MSGPACK_MODULES = [
    state_models.LabValue,
    state_models.ClinicalEvent,
    state_models.Condition,
    state_models.Patient,
    state_models.DrugEntry,
    state_models.IndicationMapping,
    state_models.AdvocatePosition,
    state_models.Finding,
    state_models.CheckRun,
    state_models.RegimenChange,
    state_models.Proposal,
    state_models.TradeOff,
    state_models.CostEntry,
    state_models.TimingEntry,
    state_models.SignoffRequest,
    state_models.ConsultState,
]


@asynccontextmanager
async def open_checkpointer() -> AsyncIterator[AsyncPostgresSaver]:
    database_url = os.environ["DATABASE_URL_POOLED"]
    pool: AsyncConnectionPool[AsyncConnection[DictRow]]
    async with AsyncConnectionPool(
        conninfo=database_url,
        kwargs=_POOL_KWARGS,
        open=False,
        connection_class=AsyncConnection[DictRow],
        # Supabase's transaction pooler closes idle connections well inside
        # psycopg_pool's own 10-minute max_idle default. Without a check
        # callback, the pool hands out a connection it hasn't verified is
        # still alive, and the first query on it fails with a bare "server
        # closed the connection unexpectedly".
        check=AsyncConnectionPool.check_connection,
    ) as pool:
        serde = JsonPlusSerializer(allowed_msgpack_modules=_ALLOWED_MSGPACK_MODULES)
        checkpointer = AsyncPostgresSaver(pool, serde=serde)
        await checkpointer.setup()
        yield checkpointer
