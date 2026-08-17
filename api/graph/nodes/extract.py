"""No-op node kept for graph topology and timing consistency. The regimen
enters already typed, from the structured entry form on submission; there is
no extraction step to perform here."""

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
