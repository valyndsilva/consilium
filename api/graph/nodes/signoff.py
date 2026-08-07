"""Clinician sign-off interrupt. Halts the run; state persisted before this
point (status=awaiting_signoff, awaiting_signoff=SignoffRequest, set by
mediate) survives a restart because the checkpointer wrote it before the
interrupt fired. Resuming re-executes this node from its own start, so it
does no work of its own beyond the interrupt call.

A rejection is not automatically terminal: if the shared revision budget
(mediate.MAX_REVISION_PASSES, also spent by coverage-floor auto-revisions)
has passes left, the run routes back to mediate with the clinician's
annotation as feedback for the next proposal, same as an automatic
coverage-floor revision. Only escalates once that budget is exhausted.
"""


from langgraph.types import interrupt

from api.graph.nodes.mediate import MAX_REVISION_PASSES
from api.graph.state import ConsultState, SignoffRequest


async def signoff(state: ConsultState) -> dict:
    proposal = state.proposals[-1]
    decision = interrupt({
        "proposal_id": proposal.id,
        "changes": [
            {
                "drug_ref": c.drug_ref,
                "action": c.action,
                "from": c.from_,
                "to": c.to,
                "reason": c.reason,
            }
            for c in proposal.changes
        ],
    })
    approved = bool(decision.get("approved"))
    annotation = decision.get("annotation")
    request = state.awaiting_signoff
    assert request is not None

    signoff_result = SignoffRequest(
        proposal_ref=request.proposal_ref,
        requested_at=request.requested_at,
        status="approved" if approved else "rejected",
        annotation=annotation,
    )

    if approved:
        return {
            "status": "running",
            "awaiting_signoff": signoff_result,
            "revision_feedback": None,
        }

    can_revise = state.revision_count < MAX_REVISION_PASSES
    return {
        "status": "running" if can_revise else "escalated",
        "awaiting_signoff": signoff_result,
        "revision_feedback": (
            f"Clinician rejected this proposal: {annotation}"
            if annotation
            else "Clinician rejected this proposal without giving a reason."
        )
        if can_revise
        else None,
    }
