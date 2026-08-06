"""Mediation, ledger, revision loop. The coverage floor is checked here by
calling the auditor's own check function, never decided by the mediator
itself: CLAUDE.md is explicit that the floor is enforced by the auditor.

Capped at two passes: a proposal that still fails the floor on the second
attempt escalates rather than iterating further.
"""

import os
from datetime import UTC, datetime

from api.agents.mediator import propose_regimen
from api.audit.coverage_floor import check_coverage_floor
from api.graph.state import (
    ConsultState,
    CostEntry,
    DrugEntry,
    SignoffRequest,
    SpecialtyId,
    TimingEntry,
    TradeOff,
)

MAX_REVISION_PASSES = 2


def _apply_changes(regimen: list[DrugEntry], changes: list) -> list[DrugEntry]:
    stopped = {c.drug_ref for c in changes if c.action == "stop"}
    return [d for d in regimen if d.id not in stopped]


def _build_ledger(changes: list, overrides: dict[str, str | None]) -> list[TradeOff]:
    ledger = []
    for change in changes:
        overriding_specialty = overrides.get(change.id)
        if overriding_specialty is not None:
            ledger.append(TradeOff(
                change_ref=change.id,
                overrides=[SpecialtyId(overriding_specialty)],
                rationale=change.reason,
            ))
    return ledger


async def mediate(state: ConsultState) -> dict:
    started_at = datetime.now(UTC)
    api_key = os.environ["GROQ_API_KEY"]

    previous_failure: str | None = None
    revision_count = state.revision_count
    costs: list[CostEntry] = []

    for attempt in range(MAX_REVISION_PASSES):
        spent = sum(e.cost_usd for e in state.cost_ledger) + sum(c.cost_usd for c in costs)
        if spent >= state.cost_ceiling:
            ended_at = datetime.now(UTC)
            return {
                "status": "escalated",
                "cost_ledger": costs,
                "revision_count": revision_count + attempt,
                "timing": [TimingEntry(
                    node="mediate", started_at=started_at, ended_at=ended_at,
                    duration_ms=(ended_at - started_at).total_seconds() * 1000,
                )],
            }

        proposal_id = f"{state.consult_id}-proposal-{len(state.proposals) + attempt + 1}"
        proposal, overrides, cost = await propose_regimen(
            state.patient, state.regimen, state.findings, state.positions,
            api_key, proposal_id, previous_failure,
        )
        costs.append(cost)

        proposed_regimen = _apply_changes(state.regimen, proposal.changes)
        coverage_findings, _ = check_coverage_floor(state.patient, proposed_regimen)

        if not coverage_findings:
            ended_at = datetime.now(UTC)
            return {
                "status": "awaiting_signoff",
                "awaiting_signoff": SignoffRequest(
                    proposal_ref=proposal.id, requested_at=ended_at,
                    status="pending", annotation=None,
                ),
                "proposals": [proposal],
                "ledger": _build_ledger(proposal.changes, overrides),
                "revision_count": revision_count + attempt,
                "cost_ledger": costs,
                "timing": [TimingEntry(
                    node="mediate", started_at=started_at, ended_at=ended_at,
                    duration_ms=(ended_at - started_at).total_seconds() * 1000,
                )],
            }

        previous_failure = "; ".join(f.human_message for f in coverage_findings)

    ended_at = datetime.now(UTC)
    return {
        "status": "escalated",
        "proposals": [proposal],
        "revision_count": revision_count + MAX_REVISION_PASSES,
        "cost_ledger": costs,
        "timing": [TimingEntry(
            node="mediate", started_at=started_at, ended_at=ended_at,
            duration_ms=(ended_at - started_at).total_seconds() * 1000,
        )],
    }
