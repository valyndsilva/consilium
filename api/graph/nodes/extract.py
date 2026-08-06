"""Dummy extract node. Phase 4 replaces this with the regimen extractor."""

from datetime import UTC, datetime

from api.graph.state import ConsultState, TimingEntry


async def extract(state: ConsultState) -> dict:
    started_at = datetime.now(UTC)
    return {
        "status": "running",
        "timing": [
            TimingEntry(
                node="extract",
                started_at=started_at,
                ended_at=datetime.now(UTC),
                duration_ms=0.0,
            )
        ],
    }
