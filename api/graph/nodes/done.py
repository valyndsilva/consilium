"""Dummy done node. Marks the run complete."""

from datetime import UTC, datetime

from api.graph.state import ConsultState, TimingEntry


async def done(state: ConsultState) -> dict:
    started_at = datetime.now(UTC)
    return {
        "status": "completed",
        "timing": [
            TimingEntry(
                node="done",
                started_at=started_at,
                ended_at=datetime.now(UTC),
                duration_ms=0.0,
            )
        ],
    }
