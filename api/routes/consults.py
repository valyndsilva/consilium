"""HTTP only. POST starts a run, GET streams node events over SSE."""

import asyncio
import json
import uuid
from datetime import UTC, date, datetime

from fastapi import APIRouter, Request
from sse_starlette.sse import EventSourceResponse

from api.graph.state import (
    ConsultId,
    ConsultState,
    DrugEntry,
    DrugRef,
    Patient,
    SpecialtyId,
)

router = APIRouter()

TERMINAL_STATUSES = {"completed", "failed", "escalated"}


def _placeholder_patient_and_regimen() -> tuple[Patient, list[DrugEntry]]:
    """Phase 0 has no fixtures yet. A single-drug placeholder exercises the
    graph without depending on phase 3 fixture work."""
    patient = Patient(
        age=82,
        sex="female",
        weight_kg=61.0,
        egfr=None,
        egfr_measured_at=None,
        conditions=[],
        events=[],
        labs={},
    )
    regimen = [
        DrugEntry(
            id=DrugRef("drug-01"),
            substance="metformin",
            dose=500,
            unit="mg",
            frequency="twice daily",
            route="oral",
            started=date(2020, 1, 1),
            prescriber_specialty=SpecialtyId("endocrinology"),
            indication_ref=None,
        )
    ]
    return patient, regimen


@router.post("/consults")
async def start_consult(request: Request) -> dict:
    graph = request.app.state.graph
    consult_id = ConsultId(f"consult-{uuid.uuid4().hex[:8]}")
    patient, regimen = _placeholder_patient_and_regimen()

    initial_state = ConsultState(
        consult_id=consult_id,
        status="created",
        created_at=datetime.now(UTC),
        patient=patient,
        regimen=regimen,
        specialties=[SpecialtyId("endocrinology")],
        cost_ceiling=5.0,
    )
    config = {"configurable": {"thread_id": consult_id}}

    first_checkpoint = asyncio.Event()

    async def run() -> None:
        async for _ in graph.astream(
            initial_state.model_dump(), config, stream_mode="updates"
        ):
            first_checkpoint.set()
        first_checkpoint.set()

    asyncio.create_task(run())
    # Wait for the first node to check in before responding, so a client that
    # immediately opens the SSE stream is guaranteed to find a checkpoint.
    await asyncio.wait_for(first_checkpoint.wait(), timeout=10)
    return {"consult_id": consult_id}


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
                "data": json.dumps(
                    {
                        "event": "snapshot",
                        "seq": seq,
                        "node": None,
                        "data": snapshot.values,
                    },
                    default=str,
                ),
            }

        if status in TERMINAL_STATUSES:
            seq += 1
            yield {
                "event": "node_update",
                "data": json.dumps(
                    {"event": "complete", "seq": seq, "node": None, "data": {}}
                ),
            }
            return

        if not snapshot.values:
            seq += 1
            yield {
                "event": "node_update",
                "data": json.dumps(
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
        async for update in graph.astream(None, config, stream_mode="updates"):
            for node_name, node_update in update.items():
                seq += 1
                yield {
                    "event": "node_update",
                    "data": json.dumps(
                        {
                            "event": "node_update",
                            "seq": seq,
                            "node": node_name,
                            "data": node_update,
                        },
                        default=str,
                    ),
                }

        seq += 1
        yield {
            "event": "node_update",
            "data": json.dumps(
                {"event": "complete", "seq": seq, "node": None, "data": {}}
            ),
        }

    return EventSourceResponse(event_generator())
