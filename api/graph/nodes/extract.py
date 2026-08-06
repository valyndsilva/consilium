"""Dummy extract node. Phase 5 replaces this with the point where a regimen
submitted through the structured entry form enters the graph; there is no
extraction step, per docs/PLAN.md phase 4."""

from datetime import UTC, datetime

from api.graph.state import ConsultState, TimingEntry


async def extract(state: ConsultState) -> dict:
    started_at = datetime.now(UTC)
    ended_at = datetime.now(UTC)
    return {
        "status": "running",
        "timing": [
            TimingEntry(
                node="extract",
                started_at=started_at,
                ended_at=ended_at,
                duration_ms=(ended_at - started_at).total_seconds() * 1000,
            )
        ],
    }
