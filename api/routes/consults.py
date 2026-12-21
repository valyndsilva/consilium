"""HTTP only. POST starts a run, GET streams node events over SSE,
POST .../approve resumes a run paused at the sign-off gate.

Starting a run is public. Every other route needs the owner token that
starting it returned; see api/routes/ownership.py."""

import asyncio
import json
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from langchain_core.runnables import RunnableConfig
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command, StateSnapshot
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import delete, insert, select, update
from sse_starlette.sse import EventSourceResponse

from api import ai_budget
from api.db import engine as db
from api.db.models import ConsultRecord
from api.graph.state import ConsultId, ConsultState, DrugEntry, Patient
from api.rate_limit import check_rate_limit
from api.routes.ownership import (
    hash_token,
    owner_token_for_new_consult,
    require_consult_owner,
    require_owner,
)

router = APIRouter()

TERMINAL_STATUSES = {"completed", "failed", "escalated"}

# The largest sample patient is under 5 KB. Every byte of a request can end
# up in a paid prompt, so an anonymous caller does not get to choose the size.
MAX_REQUEST_CHARS = 32_000
MAX_COST_CEILING = 5.0

STREAM_POLL_SECONDS = 1.0

USAGE_LIMIT = {
    "code": "usage_limit",
    "message": "The demo has reached its usage limit for now. Please try again later.",
}

# Consultations this process is running now. Without it, every open stream
# resumed the same unfinished run and repeated its model calls. In memory is
# enough: the deploy is one instance, and after a restart nothing is running.
_running: set[str] = set()


def _json_default(value: object) -> object:
    # Node return dicts and checkpoint snapshots hold live Pydantic model
    # instances (Proposal, Finding, ...), not pre-serialised dicts. Without
    # this, json.dumps falls back to str(), turning nested objects into
    # Python repr strings the frontend can't parse as JSON.
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    return str(value)


def _dump(payload: dict) -> str:
    return json.dumps(payload, default=_json_default)


def _awaiting_decision(snapshot: StateSnapshot) -> bool:
    signoff = snapshot.values.get("awaiting_signoff")
    return (
        snapshot.values.get("status") == "awaiting_signoff"
        and signoff is not None
        and signoff.status == "pending"
    )


@asynccontextmanager
async def _budget_refusals() -> AsyncIterator[None]:
    """Turns a budget refusal into a response. The page tells it apart from an
    ordinary error by its code."""
    try:
        yield
    except ai_budget.BudgetExceeded:
        raise HTTPException(status_code=503, detail=USAGE_LIMIT) from None
    except ai_budget.BudgetUnavailable:
        raise HTTPException(status_code=503, detail="the service is unavailable") from None


async def _rewind_to_signoff(
    graph: CompiledStateGraph, config: RunnableConfig, consult_id: str
) -> bool:
    """Back to the checkpoint written right before the latest sign-off
    decision, or False if there is none."""
    async for snapshot in graph.aget_state_history(config):
        if _awaiting_decision(snapshot):
            await graph.aupdate_state(snapshot.config, {})
            await _sync_consult_status(consult_id, "awaiting_signoff")
            return True
    return False


async def _stop_at_usage_limit(
    graph: CompiledStateGraph, config: RunnableConfig, consult_id: str
) -> None:
    """Ends a run the budget will not let finish. If only the report is
    missing, the decision is offered again rather than kept without one.
    Nothing else sets "failed", so that status is what tells a returning
    visitor why the run stopped."""
    if not await _rewind_to_signoff(graph, config, consult_id):
        await graph.aupdate_state(config, {"status": "failed"})
        await _sync_consult_status(consult_id, "failed")


class StartConsultRequest(BaseModel):
    patient: Patient
    regimen: list[DrugEntry] = Field(max_length=50)
    cost_ceiling: float = Field(default=MAX_COST_CEILING, ge=0, le=MAX_COST_CEILING)

    @model_validator(mode="after")
    def _check_size(self) -> "StartConsultRequest":
        if len(self.model_dump_json()) > MAX_REQUEST_CHARS:
            raise ValueError(f"a consultation is limited to {MAX_REQUEST_CHARS} characters")
        return self


class ApproveRequest(BaseModel):
    approved: bool
    annotation: str | None = Field(default=None, max_length=2000)


async def _record_consult(
    consult_id: str, status: str, created_at: datetime, owner_hash: str
) -> None:
    engine = db.pooled_engine()
    async with engine.begin() as conn:
        await conn.execute(
            insert(ConsultRecord).values(
                id=consult_id,
                status=status,
                created_at=created_at,
                owner_token_hash=owner_hash,
            )
        )
    await engine.dispose()


async def _sync_consult_status(consult_id: str, status: str) -> None:
    engine = db.pooled_engine()
    async with engine.begin() as conn:
        await conn.execute(
            update(ConsultRecord).where(ConsultRecord.id == consult_id).values(status=status)
        )
    await engine.dispose()


@router.get("/consults")
async def list_consults(owner_hash: Annotated[str, Depends(require_owner)]) -> list[dict]:
    engine = db.pooled_engine()
    async with engine.connect() as conn:
        result = await conn.execute(
            select(ConsultRecord)
            .where(ConsultRecord.owner_token_hash == owner_hash)
            .order_by(ConsultRecord.created_at.desc())
            .limit(50)
        )
        rows = result.all()
    await engine.dispose()
    return [
        {"consult_id": row.id, "status": row.status, "created_at": row.created_at.isoformat()}
        for row in rows
    ]


@router.delete("/consults/{consult_id}", dependencies=[Depends(require_consult_owner)])
async def delete_consult(consult_id: str, request: Request) -> dict:
    graph = request.app.state.graph
    await graph.checkpointer.adelete_thread(consult_id)

    engine = db.pooled_engine()
    async with engine.begin() as conn:
        await conn.execute(delete(ConsultRecord).where(ConsultRecord.id == consult_id))
    await engine.dispose()
    return {"consult_id": consult_id, "deleted": True}


@router.post("/consults", dependencies=[Depends(check_rate_limit)])
async def start_consult(
    request: Request,
    body: StartConsultRequest,
    owner_token: Annotated[str, Depends(owner_token_for_new_consult)],
) -> dict:
    async with _budget_refusals():
        await ai_budget.start_run()

    graph = request.app.state.graph
    consult_id = ConsultId(f"consult-{uuid.uuid4().hex[:8]}")
    created_at = datetime.now(UTC)

    initial_state = ConsultState(
        consult_id=consult_id,
        status="created",
        created_at=created_at,
        patient=body.patient,
        regimen=body.regimen,
        specialties=[],
        cost_ceiling=body.cost_ceiling,
    )
    config: RunnableConfig = {"configurable": {"thread_id": consult_id}}

    await _record_consult(consult_id, "created", created_at, hash_token(owner_token))

    first_checkpoint = asyncio.Event()

    async def run() -> None:
        try:
            async for _ in graph.astream(
                initial_state.model_dump(), config, stream_mode="updates"
            ):
                first_checkpoint.set()
            first_checkpoint.set()
            snapshot = await graph.aget_state(config)
            final_status = snapshot.values.get("status", "created")
            await _sync_consult_status(consult_id, final_status)
        except ai_budget.BudgetExceeded:
            await _stop_at_usage_limit(graph, config, consult_id)
        finally:
            _running.discard(consult_id)

    _running.add(consult_id)
    asyncio.create_task(run())
    await asyncio.wait_for(first_checkpoint.wait(), timeout=10)
    return {"consult_id": consult_id, "owner_token": owner_token}


@router.post(
    "/consults/{consult_id}/approve",
    dependencies=[Depends(require_consult_owner), Depends(check_rate_limit)],
)
async def approve_consult(consult_id: str, body: ApproveRequest, request: Request) -> dict:
    # A rejection with revision budget left resumes straight into a real
    # mediate pass (a Groq call), same cost as the original proposal. Block
    # until only the first update, same pattern as start_consult, so the
    # caller isn't stuck waiting the entire pass out with no feedback; the
    # frontend reconnects to /stream to watch what happens next live.
    graph = request.app.state.graph
    config: RunnableConfig = {"configurable": {"thread_id": consult_id}}

    # Before the decision is recorded, so a refusal leaves it still pending. A
    # rejection writes no report and needs no budget.
    if body.approved:
        async with _budget_refusals():
            await ai_budget.check_room_for_report()

    snapshot = await graph.aget_state(config)
    if consult_id in _running or not _awaiting_decision(snapshot):
        raise HTTPException(status_code=409, detail="this consultation is not awaiting a decision")

    first_update = asyncio.Event()

    async def run() -> None:
        try:
            async for _ in graph.astream(
                Command(resume={"approved": body.approved, "annotation": body.annotation}),
                config,
                stream_mode="updates",
            ):
                first_update.set()
            first_update.set()
            snapshot = await graph.aget_state(config)
            final_status = snapshot.values.get("status")
            if final_status:
                await _sync_consult_status(consult_id, final_status)
        except ai_budget.BudgetExceeded:
            await _stop_at_usage_limit(graph, config, consult_id)
        finally:
            _running.discard(consult_id)

    _running.add(consult_id)
    asyncio.create_task(run())
    await asyncio.wait_for(first_update.wait(), timeout=10)
    return {"consult_id": consult_id}


@router.post("/consults/{consult_id}/revert", dependencies=[Depends(require_consult_owner)])
async def revert_consult(consult_id: str, request: Request) -> dict:
    """Rewinds the thread to the checkpoint written right before the most
    recent sign-off decision, undoing an approve or reject made in error.
    Uses LangGraph's own checkpoint history rather than any bespoke undo
    logic: aupdate_state on an older checkpoint's config forks the thread's
    head back to it, discarding everything decided after. Verified live
    before wiring this in; see docs/decisions/.
    """
    graph = request.app.state.graph
    config: RunnableConfig = {"configurable": {"thread_id": consult_id}}

    # The report is still being written. Rewinding now would be overwritten
    # when it finishes, and the decision would silently come back.
    if consult_id in _running:
        raise HTTPException(status_code=409, detail={
            "code": "still_running", "message": "this consultation is still running",
        })

    current = await graph.aget_state(config)
    if not current.values:
        raise HTTPException(status_code=404, detail=f"no checkpoint for {consult_id}")
    current_signoff = current.values.get("awaiting_signoff")
    if current.values.get("status") == "awaiting_signoff" and (
        current_signoff is None or current_signoff.status == "pending"
    ):
        raise HTTPException(status_code=409, detail="no decision has been made yet, nothing to revert")

    if not await _rewind_to_signoff(graph, config, consult_id):
        raise HTTPException(status_code=409, detail="no prior sign-off decision found to revert to")
    return {"consult_id": consult_id, "status": "awaiting_signoff"}


@router.get("/consults/{consult_id}/stream", dependencies=[Depends(require_consult_owner)])
async def stream_consult(consult_id: str, request: Request) -> EventSourceResponse:
    graph = request.app.state.graph
    config: RunnableConfig = {"configurable": {"thread_id": consult_id}}

    async def event_generator():
        seq = 0

        def envelope(event: str, node: str | None, data: object) -> dict:
            nonlocal seq
            seq += 1
            return {
                "event": "node_update",
                "data": _dump({"event": event, "seq": seq, "node": node, "data": data}),
            }

        def settled(snapshot: StateSnapshot) -> bool:
            status = snapshot.values.get("status")
            return status in TERMINAL_STATUSES or status == "awaiting_signoff"

        while True:
            # Read before the snapshot: once this is False the run has saved
            # everything, so a completed stream means a decision is accepted.
            running = consult_id in _running
            snapshot = await graph.aget_state(config)
            if not snapshot.values:
                yield envelope("error", None, {"message": f"no checkpoint for {consult_id}"})
                return
            yield envelope("snapshot", None, snapshot.values)
            if running:
                await asyncio.sleep(STREAM_POLL_SECONDS)
            elif settled(snapshot):
                break
            elif consult_id not in _running:
                # Resuming with None input continues from the last completed
                # node in the checkpoint. Nothing in this process is running
                # it, so an earlier process was stopped part way through, or a
                # node failed. Resuming repeats that node's model calls, so it
                # is limited like starting a run.
                try:
                    await check_rate_limit(request)
                except HTTPException as limited:
                    yield envelope("error", None, {"code": "rate_limited", "message": limited.detail})
                    return
                _running.add(consult_id)
                try:
                    async for graph_update in graph.astream(None, config, stream_mode="updates"):
                        for node_name, node_update in graph_update.items():
                            yield envelope("node_update", node_name, node_update)
                except ai_budget.BudgetExceeded:
                    await _stop_at_usage_limit(graph, config, consult_id)
                finally:
                    _running.discard(consult_id)
                snapshot = await graph.aget_state(config)
                yield envelope("snapshot", None, snapshot.values)
                break

        if snapshot.values["status"] == "failed":
            yield envelope("error", None, USAGE_LIMIT)
            return
        yield envelope("complete", None, {})

    return EventSourceResponse(event_generator())
