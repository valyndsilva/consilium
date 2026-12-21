"""Async engines for the application's own tables, on the pooled connection."""

import asyncio
import os
from weakref import WeakKeyDictionary

from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

_shared: WeakKeyDictionary[asyncio.AbstractEventLoop, AsyncEngine] = WeakKeyDictionary()


def _database_url() -> str:
    return os.environ["DATABASE_URL_POOLED"].replace("postgresql://", "postgresql+psycopg://", 1)


def pooled_engine() -> AsyncEngine:
    # Transaction-mode pooler recycles the backend server connection between
    # statements; a client-side cached prepared statement can end up
    # executed against a different server connection than the one that
    # prepared it. Same gotcha as api/db/checkpointer.py, same fix.
    return create_async_engine(_database_url(), connect_args={"prepare_threshold": None})


def shared_engine() -> AsyncEngine:
    """Keeps its connections open between uses, for work done around every AI
    call: the API and the database are on different continents, so opening one
    each time would add seconds to a run. Connections belong to the event loop
    that opened them, hence one engine per loop. Autocommit, because each use
    is a single statement."""
    loop = asyncio.get_running_loop()
    if loop not in _shared:
        _shared[loop] = create_async_engine(
            _database_url(),
            connect_args={"prepare_threshold": None, "connect_timeout": 5},
            isolation_level="AUTOCOMMIT",
            pool_pre_ping=True,
        )
    return _shared[loop]
