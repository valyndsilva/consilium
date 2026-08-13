"""Real node: one specialty advocate per specialty present in the regimen,
fanned out concurrently. A per-agent timeout and a partial-failure path mean
one advocate failing degrades the run rather than failing it outright.

Concurrent versus sequential timing: each advocate's own duration is
recorded individually (the sequential-equivalent sum), alongside the actual
wall-clock time of the gather call (the concurrent time). Both live in
state.timing; see docs/decisions/ for the measured comparison.
"""

import asyncio
import logging
import os
from datetime import UTC, datetime

from api.agents.specialty_advocate import specialty_advocate
from api.graph.state import (
    AdvocatePosition,
    ConsultState,
    CostEntry,
    SpecialtyId,
    TimingEntry,
)

logger = logging.getLogger(__name__)

ADVOCATE_TIMEOUT_SECONDS = 20.0


async def _run_one(
    specialty: str,
    state: ConsultState,
    groq_key: str,
) -> tuple[str, AdvocatePosition | None, CostEntry | None, TimingEntry]:
    started_at = datetime.now(UTC)
    position: AdvocatePosition | None = None
    cost: CostEntry | None = None
    try:
        position, cost = await asyncio.wait_for(
            specialty_advocate(
                SpecialtyId(specialty), state.patient, state.regimen,
                state.indication_mappings, groq_key,
            ),
            timeout=ADVOCATE_TIMEOUT_SECONDS,
        )
    except Exception:
        logger.exception("advocate for %s failed, run continues degraded", specialty)
    ended_at = datetime.now(UTC)
    timing = TimingEntry(
        node=f"advocate:{specialty}", started_at=started_at, ended_at=ended_at,
        duration_ms=(ended_at - started_at).total_seconds() * 1000,
    )
    return specialty, position, cost, timing


async def advocates(state: ConsultState) -> dict:
    specialties = sorted({d.prescriber_specialty for d in state.regimen})
    # Unset on local dev and the eval harness; set on the live public deploy
    # to bound per-run Groq/Voyage spend from an unauthenticated visitor.
    max_specialties = os.environ.get("MAX_LIVE_SPECIALTIES")
    if max_specialties:
        specialties = specialties[: int(max_specialties)]
    groq_key = os.environ["GROQ_API_KEY"]

    spent = sum(entry.cost_usd for entry in state.cost_ledger)
    if spent >= state.cost_ceiling:
        logger.warning("cost ceiling reached before advocate fan-out, skipping")
        return {"specialties": [SpecialtyId(s) for s in specialties], "positions": {}}

    fanout_started = datetime.now(UTC)
    results = await asyncio.gather(
        *[_run_one(sp, state, groq_key) for sp in specialties]
    )
    fanout_ended = datetime.now(UTC)

    positions: dict[SpecialtyId, AdvocatePosition] = {}
    timings: list[TimingEntry] = []
    costs: list[CostEntry] = []
    for specialty, position, cost, timing in results:
        timings.append(timing)
        if position is not None:
            positions[SpecialtyId(specialty)] = position
        if cost is not None:
            costs.append(cost)

    concurrent_ms = (fanout_ended - fanout_started).total_seconds() * 1000
    sequential_ms = sum(t.duration_ms for t in timings if t.duration_ms is not None)
    timings.append(TimingEntry(
        node="advocates_fanout_concurrent", started_at=fanout_started,
        ended_at=fanout_ended, duration_ms=concurrent_ms,
    ))
    timings.append(TimingEntry(
        node="advocates_fanout_sequential_equivalent", started_at=fanout_started,
        ended_at=fanout_ended, duration_ms=sequential_ms,
    ))

    return {
        "specialties": [SpecialtyId(s) for s in specialties],
        "positions": positions,
        "cost_ledger": costs,
        "timing": timings,
    }
