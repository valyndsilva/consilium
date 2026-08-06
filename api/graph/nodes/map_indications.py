"""Real node: calls the indication mapper agent."""

import os
from datetime import UTC, datetime

from api.agents.indication_mapper import map_indications as run_indication_mapper
from api.graph.state import ConsultState, TimingEntry


async def map_indications(state: ConsultState) -> dict:
    started_at = datetime.now(UTC)
    mappings, cost = await run_indication_mapper(
        state.patient, state.regimen, os.environ["GROQ_API_KEY"]
    )
    return {
        "indication_mappings": mappings,
        "cost_ledger": [cost] if cost is not None else [],
        "timing": [
            TimingEntry(
                node="map_indications",
                started_at=started_at,
                ended_at=datetime.now(UTC),
                duration_ms=(datetime.now(UTC) - started_at).total_seconds() * 1000,
            )
        ],
    }
