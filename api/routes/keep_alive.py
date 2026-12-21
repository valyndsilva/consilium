"""Authenticated database touch for the daily Vercel schedule.

Supabase pauses a free project after a week of low database activity, and
/health deliberately never reaches Postgres. This reads at most one row and
returns none of it.
"""

import logging
import os
import secrets
import time
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException
from psycopg import AsyncConnection

logger = logging.getLogger(__name__)

router = APIRouter()


async def require_keep_alive_token(
    authorization: Annotated[str | None, Header()] = None,
) -> None:
    token = os.environ.get("KEEP_ALIVE_TOKEN")
    # An unset token closes the endpoint rather than opening it.
    if not token:
        raise HTTPException(status_code=503, detail="keep-alive is not configured")
    # Compared as bytes: compare_digest raises on non-ASCII str input, which
    # would let a malformed header cause a 500 instead of a 401.
    if not secrets.compare_digest((authorization or "").encode(), f"Bearer {token}".encode()):
        raise HTTPException(status_code=401, detail="unauthorised")


async def touch_database() -> None:
    # Transaction-mode pooler, so no prepared statements. Same reason as
    # api/db/checkpointer.py.
    async with await AsyncConnection.connect(
        os.environ["DATABASE_URL_POOLED"], prepare_threshold=None, connect_timeout=15
    ) as conn:
        await conn.execute("SELECT id FROM consult_records LIMIT 1")


@router.post("/keep-alive", dependencies=[Depends(require_keep_alive_token)])
async def keep_alive() -> dict[str, str]:
    started = time.perf_counter()
    await touch_database()
    logger.info("keep-alive query ok in %d ms", (time.perf_counter() - started) * 1000)
    return {"status": "ok"}
