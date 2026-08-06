"""HTTP only. POST starts a run, GET streams node events over SSE,
POST .../approve resumes a run paused at the sign-off gate."""

import asyncio
import json
import os
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Request
from langgraph.types import Command
from pydantic import BaseModel
from sqlalchemy import insert, update
from sqlalchemy.ext.asyncio import create_async_engine
from sse_starlette.sse import EventSourceResponse

from api.db.models import ConsultRecord
from api.graph.state import ConsultId, ConsultState, DrugEntry, Patient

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


@router.post("/consults")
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
    graph = request.app.state.graph
    config = {"configurable": {"thread_id": consult_id}}

    async for _ in graph.astream(
        Command(resume={"approved": body.approved, "annotation": body.annotation}),
        config,
        stream_mode="updates",
    ):
        pass

    snapshot = await graph.aget_state(config)
    final_status = snapshot.values.get("status")
    if final_status:
        await _sync_consult_status(os.environ["DATABASE_URL_DIRECT"], consult_id, final_status)
    return {"consult_id": consult_id, "status": final_status}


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
