"""Dummy review node. Phase 2 replaces this with the auditor.

Holds for a few seconds so the phase 0 resumability test has a real window to
kill the API process mid-run rather than racing three near-instant no-ops.
"""

import asyncio
from datetime import UTC, datetime

from api.graph.state import ConsultState, TimingEntry


async def review(state: ConsultState) -> dict:
    started_at = datetime.now(UTC)
    await asyncio.sleep(8)
    ended_at = datetime.now(UTC)
    return {
        "timing": [
            TimingEntry(
                node="review",
                started_at=started_at,
                ended_at=ended_at,
                duration_ms=(ended_at - started_at).total_seconds() * 1000,
            )
        ],
    }
