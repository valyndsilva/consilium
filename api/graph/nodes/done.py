"""Dummy done node. Marks the run complete.

Only promotes status to "completed" from "running" (the approved path).
Signoff sets "escalated" on rejection, and mediate sets it after two revision
passes still fail the coverage floor; overwriting either to "completed" here
would discard the one piece of information a clinician most needs from the
run history: whether it was approved or rejected.
"""

from datetime import UTC, datetime

from api.graph.state import ConsultState, TimingEntry


async def done(state: ConsultState) -> dict:
    started_at = datetime.now(UTC)
    ended_at = datetime.now(UTC)
    final_status = "completed" if state.status == "running" else state.status
    return {
        "status": final_status,
        "timing": [
            TimingEntry(
                node="done",
                started_at=started_at,
                ended_at=ended_at,
                duration_ms=(ended_at - started_at).total_seconds() * 1000,
            )
        ],
    }
