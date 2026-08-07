# Reverting a sign-off decision: checkpoint rewind, not bespoke undo

## Context

A clinician can mis-click approve or reject. There was no way back: once
signoff resumes the interrupt, the decision is committed to that checkpoint
and the run proceeds (mediate for a rejection with revision budget left, or
report/done otherwise).

## Decision

Use LangGraph's own checkpoint history rather than write bespoke undo logic.
`AsyncPostgresSaver` already writes a checkpoint after every node, including
the one mediate writes immediately before the sign-off interrupt fires. That
checkpoint (`status="awaiting_signoff"`, `awaiting_signoff.status="pending"`)
is a complete, valid state on its own.

`POST /consults/{id}/revert`:

1. Walks `graph.aget_state_history(config)` newest-first until it finds that
   checkpoint — the one written right before the most recent decision.
2. Calls `graph.aupdate_state(target.config, {})`, which forks the thread's
   head back to it. Everything decided after (the approval, the report, or
   the revision proposal a rejection triggered) is discarded from the head;
   the old checkpoints remain in Postgres but are no longer reachable from
   `aget_state`'s default (latest) read.
3. The clinician is back at the same interrupt, deciding again.

## Why not a bespoke undo

A hand-rolled "restore these specific fields" undo would need to know every
field a decision could have touched (`status`, `awaiting_signoff`,
`revision_feedback`, `revision_count`, `proposals`, `ledger`, `report`,
`cost_ledger`) and keep that list in sync as the state model grows. The
checkpoint the graph already wrote is authoritative and complete; reusing it
means revert can never drift out of sync with what mediate and signoff
actually produce.

## Verified before wiring in

Live-tested against a real fixture (`patient_a`) with an in-memory
checkpointer before touching the Postgres-backed API: approve, revert,
confirm status returns to `awaiting_signoff` with `report` cleared, then
reject for real and confirm the reject-loop-into-mediation feature (see
`api/graph/nodes/signoff.py`) still composes correctly on top of a reverted
state.

## Limits

Reverts only to the immediately preceding decision, not an arbitrary point in
history — walking further back would mean re-deciding whether to also
discard advocate positions or findings from that point, a different and
riskier feature. If nothing has been decided yet (`status="awaiting_signoff"`
and still `pending`), revert returns 409: there is nothing to undo.
