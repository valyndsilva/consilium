"""In-memory per-IP rate limiter for the live public deploy.

A single Render free-tier instance with no shared state between processes is
fine for this: losing counts on a restart is an acceptable trade for not
needing Redis at this scale. RATE_LIMIT_PER_HOUR unset (the default) turns
this off entirely, so local dev and the eval harness are never limited; only
the deployed instance sets it.
"""

import os
import time
from collections import defaultdict

from fastapi import HTTPException, Request

_WINDOW_SECONDS = 3600
_requests: dict[str, list[float]] = defaultdict(list)


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


async def check_rate_limit(request: Request) -> None:
    limit = os.environ.get("RATE_LIMIT_PER_HOUR")
    if not limit:
        return
    max_requests = int(limit)
    ip = _client_ip(request)
    now = time.monotonic()
    window_start = now - _WINDOW_SECONDS
    recent = [t for t in _requests[ip] if t > window_start]
    if len(recent) >= max_requests:
        raise HTTPException(
            status_code=429,
            detail="too many consultations from this address, try again later",
        )
    recent.append(now)
    _requests[ip] = recent
