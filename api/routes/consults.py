"""HTTP only. POST starts a run, GET streams node events over SSE,
POST .../approve resumes a run paused at the sign-off gate."""

import asyncio
import json
import os
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from langgraph.types import Command
from pydantic import BaseModel
from sqlalchemy import delete, insert, select, update
from sqlalchemy.ext.asyncio import create_async_engine
from sse_starlette.sse import EventSourceResponse

from api.db.models import ConsultRecord
from api.graph.state import ConsultId, ConsultState, DrugEntry, Patient
from api.rate_limit import check_rate_limit

router = APIRouter()

TERMINAL_STATUSES = {"completed", "failed", "escalated"}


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


class StartConsultRequest(BaseModel):
    patient: Patient
    regimen: list[DrugEntry]
    cost_ceiling: float = 5.0


class ApproveRequest(BaseModel):
    approved: bool
    annotation: str | None = None


async def _record_consult(database_url: str, consult_id: str, status: str, created_at: datetime) -> None:
    engine = create_async_engine(database_url.replace("postgresql://", "postgresql+psycopg://", 1))
    async with engine.begin() as conn:
        await conn.execute(
            insert(ConsultRecord).values(id=consult_id, status=status, created_at=created_at)
        )
    await engine.dispose()


async def _sync_consult_status(database_url: str, consult_id: str, status: str) -> None:
    engine = create_async_engine(database_url.replace("postgresql://", "postgresql+psycopg://", 1))
    async with engine.begin() as conn:
        await conn.execute(
            update(ConsultRecord).where(ConsultRecord.id == consult_id).values(status=status)
        )
    await engine.dispose()


@router.get("/consults")
async def list_consults() -> list[dict]:
    engine = create_async_engine(
        os.environ["DATABASE_URL_DIRECT"].replace("postgresql://", "postgresql+psycopg://", 1)
    )
    async with engine.connect() as conn:
        result = await conn.execute(
            select(ConsultRecord).order_by(ConsultRecord.created_at.desc()).limit(50)
        )
        rows = result.all()
    await engine.dispose()
    return [
        {"consult_id": row.id, "status": row.status, "created_at": row.created_at.isoformat()}
        for row in rows
    ]


@router.delete("/consults/{consult_id}")
async def delete_consult(consult_id: str, request: Request) -> dict:
    graph = request.app.state.graph
    await graph.checkpointer.adelete_thread(consult_id)

    engine = create_async_engine(
        os.environ["DATABASE_URL_DIRECT"].replace("postgresql://", "postgresql+psycopg://", 1)
    )
    async with engine.begin() as conn:
        await conn.execute(delete(ConsultRecord).where(ConsultRecord.id == consult_id))
    await engine.dispose()
    return {"consult_id": consult_id, "deleted": True}


@router.post("/consults", dependencies=[Depends(check_rate_limit)])
async def start_consult(request: Request, body: StartConsultRequest) -> dict:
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
    config = {"configurable": {"thread_id": consult_id}}

    await _record_consult(os.environ["DATABASE_URL_DIRECT"], consult_id, "created", created_at)

    first_checkpoint = asyncio.Event()

    async def run() -> None:
        async for _ in graph.astream(
            initial_state.model_dump(), config, stream_mode="updates"
        ):
            first_checkpoint.set()
        first_checkpoint.set()
        snapshot = await graph.aget_state(config)
        final_status = snapshot.values.get("status", "created")
        await _sync_consult_status(os.environ["DATABASE_URL_DIRECT"], consult_id, final_status)

    asyncio.create_task(run())
    await asyncio.wait_for(first_checkpoint.wait(), timeout=10)
    return {"consult_id": consult_id}


@router.post("/consults/{consult_id}/approve")
async def approve_consult(consult_id: str, body: ApproveRequest, request: Request) -> dict:
    # A rejection with revision budget left resumes straight into a real
    # mediate pass (a Groq call), same cost as the original proposal. Block
    # until only the first update, same pattern as start_consult, so the
    # caller isn't stuck waiting the entire pass out with no feedback; the
    # frontend reconnects to /stream to watch what happens next live.
    graph = request.app.state.graph
    config = {"configurable": {"thread_id": consult_id}}

    first_update = asyncio.Event()

    async def run() -> None:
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
            await _sync_consult_status(os.environ["DATABASE_URL_DIRECT"], consult_id, final_status)

    asyncio.create_task(run())
    await asyncio.wait_for(first_update.wait(), timeout=10)
    return {"consult_id": consult_id}


@router.post("/consults/{consult_id}/revert")
async def revert_consult(consult_id: str, request: Request) -> dict:
    """Rewinds the thread to the checkpoint written right before the most
    recent sign-off decision, undoing an approve or reject made in error.
    Uses LangGraph's own checkpoint history rather than any bespoke undo
    logic: aupdate_state on an older checkpoint's config forks the thread's
    head back to it, discarding everything decided after. Verified live
    before wiring this in; see docs/decisions/.
    """
    graph = request.app.state.graph
    config = {"configurable": {"thread_id": consult_id}}

    current = await graph.aget_state(config)
    if not current.values:
        raise HTTPException(status_code=404, detail=f"no checkpoint for {consult_id}")
    current_signoff = current.values.get("awaiting_signoff")
    if current.values.get("status") == "awaiting_signoff" and (
        current_signoff is None or current_signoff.status == "pending"
    ):
        raise HTTPException(status_code=409, detail="no decision has been made yet, nothing to revert")

    target = None
    async for snapshot in graph.aget_state_history(config):
        awaiting = snapshot.values.get("awaiting_signoff")
        if snapshot.values.get("status") == "awaiting_signoff" and awaiting is not None and awaiting.status == "pending":
            target = snapshot
            break

    if target is None:
        raise HTTPException(status_code=409, detail="no prior sign-off decision found to revert to")

    await graph.aupdate_state(target.config, {})
    await _sync_consult_status(os.environ["DATABASE_URL_DIRECT"], consult_id, "awaiting_signoff")
    return {"consult_id": consult_id, "status": "awaiting_signoff"}


@router.get("/consults/{consult_id}/stream")
async def stream_consult(consult_id: str, request: Request) -> EventSourceResponse:
    graph = request.app.state.graph
    config = {"configurable": {"thread_id": consult_id}}

    async def event_generator():
        seq = 0

        snapshot = await graph.aget_state(config)
        status = snapshot.values.get("status") if snapshot.values else None
        if snapshot.values:
            seq += 1
            yield {
                "event": "node_update",
                "data": _dump(
                    {
                        "event": "snapshot",
                        "seq": seq,
                        "node": None,
                        "data": snapshot.values,
                    }
                ),
            }

        if status in TERMINAL_STATUSES or status == "awaiting_signoff":
            seq += 1
            yield {
                "event": "node_update",
                "data": _dump(
                    {"event": "complete", "seq": seq, "node": None, "data": {}}
                ),
            }
            return

        if not snapshot.values:
            seq += 1
            yield {
                "event": "node_update",
                "data": _dump(
                    {
                        "event": "error",
                        "seq": seq,
                        "node": None,
                        "data": {"message": f"no checkpoint for {consult_id}"},
                    }
                ),
            }
            return

        # Resuming with None input continues from the last completed node in
        # the checkpoint, whether this process ran the earlier nodes or a
        # previous process did before being killed.
        async for graph_update in graph.astream(None, config, stream_mode="updates"):
            for node_name, node_update in graph_update.items():
                seq += 1
                yield {
                    "event": "node_update",
                    "data": _dump(
                        {
                            "event": "node_update",
                            "seq": seq,
                            "node": node_name,
                            "data": node_update,
                        }
                    ),
                }

        seq += 1
        yield {
            "event": "node_update",
            "data": _dump(
                {"event": "complete", "seq": seq, "node": None, "data": {}}
            ),
        }

    return EventSourceResponse(event_generator())
