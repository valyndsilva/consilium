"""Runs the phase 2 auditor for real: the seven deterministic checks, zero
LLM calls, against the regimen advocates just argued over."""

from datetime import UTC, datetime

from api.audit.run import run_audit
from api.graph.state import ConsultState, TimingEntry


async def review(state: ConsultState) -> dict:
    started_at = datetime.now(UTC)
    findings, audit_log = run_audit(state.patient, state.regimen, state.created_at.date())
    ended_at = datetime.now(UTC)
    return {
        "findings": findings,
        "audit_log": audit_log,
        "timing": [
            TimingEntry(
                node="review",
                started_at=started_at,
                ended_at=ended_at,
                duration_ms=(ended_at - started_at).total_seconds() * 1000,
            )
        ],
    }
