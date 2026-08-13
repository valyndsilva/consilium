"""Mediation, ledger, revision loop. The coverage floor is checked here by
calling the auditor's own check function, never decided by the mediator
itself: CLAUDE.md is explicit that the floor is enforced by the auditor.

Capped at two passes total, a single shared budget: a proposal that still
fails the coverage floor on the second attempt escalates rather than
iterating further, and the same budget is spent by a clinician rejecting a
proposal (see signoff.py), which re-enters this node with revision_feedback
set. Either way, mediate has been asked to try again at most twice before
the run must escalate rather than loop indefinitely.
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

# Unset on local dev and the eval harness (default 2, matches PLAN.md's
# phase 5 spec); set MAX_LIVE_REVISION_PASSES on the live public deploy to
# bound per-run Groq spend from an unauthenticated visitor (PLAN.md's phase
# 8 spec: capped at one revision pass there).
MAX_REVISION_PASSES = int(os.environ.get("MAX_LIVE_REVISION_PASSES", "2"))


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

    previous_failure: str | None = state.revision_feedback
    # A clinician rejection that lands here is itself one spent revision,
    # on top of whatever coverage-floor-triggered retries this invocation's
    # own loop below spends (counted via `attempt`). Without this, a second
    # mediate() invocation would start its local attempt counter back at 0
    # and undercount the total passes used across the whole consult.
    revision_count = state.revision_count + (1 if state.revision_feedback else 0)
    costs: list[CostEntry] = []

    remaining_passes = MAX_REVISION_PASSES - revision_count
    if remaining_passes <= 0:
        ended_at = datetime.now(UTC)
        return {
            "status": "escalated",
            "revision_count": revision_count,
            "revision_feedback": None,
            "timing": [TimingEntry(
                node="mediate", started_at=started_at, ended_at=ended_at,
                duration_ms=(ended_at - started_at).total_seconds() * 1000,
            )],
        }

    for attempt in range(remaining_passes):
        spent = sum(e.cost_usd for e in state.cost_ledger) + sum(c.cost_usd for c in costs)
        if spent >= state.cost_ceiling:
            ended_at = datetime.now(UTC)
            return {
                "status": "escalated",
                "cost_ledger": costs,
                "revision_count": revision_count + attempt,
                "revision_feedback": None,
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
                "revision_feedback": None,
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
        "revision_count": revision_count + remaining_passes,
        "revision_feedback": None,
        "cost_ledger": costs,
        "timing": [TimingEntry(
            node="mediate", started_at=started_at, ended_at=ended_at,
            duration_ms=(ended_at - started_at).total_seconds() * 1000,
        )],
    }
