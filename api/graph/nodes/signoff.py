"""Clinician sign-off interrupt. Halts the run; state persisted before this
point (status=awaiting_signoff, awaiting_signoff=SignoffRequest, set by
mediate) survives a restart because the checkpointer wrote it before the
interrupt fired. Resuming re-executes this node from its own start, so it
does no work of its own beyond the interrupt call.
"""


from langgraph.types import interrupt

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
    request = state.awaiting_signoff
    assert request is not None
    return {
        "status": "running" if approved else "escalated",
        "awaiting_signoff": SignoffRequest(
            proposal_ref=request.proposal_ref,
            requested_at=request.requested_at,
            status="approved" if approved else "rejected",
            annotation=decision.get("annotation"),
        ),
    }
