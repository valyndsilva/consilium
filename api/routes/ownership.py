"""Who may touch a consultation: only the browser that started it.

There are no accounts. Starting a consultation issues a random owner token,
sent back on later requests as a bearer token. Only its hash is stored. A
consult id is an address, never proof of ownership. See
docs/decisions/0006-owner-tokens-for-consultations.md.
"""

import hashlib
import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException
from sqlalchemy import select

from api.db import engine as db
from api.db.models import ConsultRecord


def hash_token(token: str) -> str:
    # Unsalted SHA-256 is enough here: the input is 256 random bits, not a
    # password someone chose, so there is nothing to guess from the hash.
    return hashlib.sha256(token.encode()).hexdigest()


def bearer_token(authorization: Annotated[str | None, Header()] = None) -> str | None:
    scheme, _, token = (authorization or "").partition(" ")
    return token.strip() or None if scheme.lower() == "bearer" else None


def require_owner(token: Annotated[str | None, Depends(bearer_token)]) -> str:
    if token is None:
        raise HTTPException(
            status_code=401,
            detail="an owner token is required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return hash_token(token)


async def require_consult_owner(
    consult_id: str, owner_hash: Annotated[str, Depends(require_owner)]
) -> None:
    engine = db.pooled_engine()
    async with engine.connect() as conn:
        owned = await conn.scalar(
            select(ConsultRecord.id).where(
                ConsultRecord.id == consult_id,
                ConsultRecord.owner_token_hash == owner_hash,
            )
        )
    await engine.dispose()
    # The same answer whether the consultation is missing or someone else's,
    # so a guessed id reveals nothing.
    if owned is None:
        raise HTTPException(status_code=404, detail="consultation not found")


async def owner_token_for_new_consult(
    token: Annotated[str | None, Depends(bearer_token)],
) -> str:
    """Reuses a token this server issued, otherwise issues one. A token the
    caller made up is replaced, so nobody can end up with a guessable one."""
    if token is not None:
        engine = db.pooled_engine()
        async with engine.connect() as conn:
            known = await conn.scalar(
                select(ConsultRecord.id)
                .where(ConsultRecord.owner_token_hash == hash_token(token))
                .limit(1)
            )
        await engine.dispose()
        if known is not None:
            return token
    return secrets.token_urlsafe(32)
