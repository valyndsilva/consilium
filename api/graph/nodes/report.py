"""Writes the report after sign-off approval."""

import os
from datetime import UTC, datetime

from api.agents.report_writer import write_report
from api.graph.state import ConsultState, TimingEntry


async def report(state: ConsultState) -> dict:
    started_at = datetime.now(UTC)
    if state.status == "escalated" or not state.proposals:
        return {}

    text, cost = await write_report(
        state.findings, state.proposals[-1], state.ledger, os.environ["GROQ_API_KEY"]
    )
    ended_at = datetime.now(UTC)
    return {
        "report": text,
        "cost_ledger": [cost],
        "timing": [TimingEntry(
            node="report", started_at=started_at, ended_at=ended_at,
            duration_ms=(ended_at - started_at).total_seconds() * 1000,
        )],
    }
