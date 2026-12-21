"""Saved consultations must stay readable.

LangGraph rebuilds only the types api/db/checkpointer.py registers. Anything
else comes back as a plain dict, with a log line and no error, so a forgotten
model would surface later as a broken consultation.
"""

import asyncio
from collections.abc import Iterator
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, get_args

import pytest
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.types import Command
from pydantic import BaseModel

from api.db.checkpointer import _ALLOWED_MSGPACK_MODULES, open_checkpointer
from api.graph.graph import build_graph
from api.graph.state import ConsultState

# full_state() as langgraph-checkpoint 4.1.1 saved it on 2026-12-21. Never
# regenerate it to make a test pass: consultations already saved in this
# format would still fail.
SAVED = Path(__file__).parent / "consult_state_4_1_1.msgpack"

NOW = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)


def full_state() -> ConsultState:
    """At the sign-off gate, with at least one of every model."""
    return ConsultState.model_validate({
        "consult_id": "consult-test", "status": "awaiting_signoff", "created_at": NOW,
        "patient": {
            "age": 79, "sex": "female", "weight_kg": 68.0,
            "egfr": 41.0, "egfr_measured_at": date(2026, 5, 20),
            "conditions": [{"id": "insomnia", "name": "insomnia", "active": True}],
            "events": [{"type": "fall", "occurred_at": date(2026, 5, 10), "description": "fall"}],
            "labs": {
                "sodium": {"value": 138.0, "unit": "mmol/L", "measured_at": date(2026, 5, 20)},
                "potassium": None,
            },
        },
        "regimen": [{
            "id": "diazepam", "substance": "diazepam", "dose": 5.0, "unit": "mg",
            "frequency": "at night", "route": "oral", "started": date(2024, 1, 1),
            "prescriber_specialty": "psychiatry", "indication_ref": "insomnia",
        }],
        "specialties": ["psychiatry"],
        "positions": {"psychiatry": {
            "specialty": "psychiatry", "defended": ["diazepam"], "rationale": "sleep",
            "guideline_refs": ["g1"], "objections": ["rebound insomnia"],
        }},
        "indication_mappings": [
            {"drug_ref": "diazepam", "condition_ref": "insomnia", "rationale": "sleep"},
        ],
        "findings": [{
            "rule_id": "STOPP-D5", "verdict": "fail", "severity": "high",
            "affected_drugs": ["diazepam"], "evidence": "fall", "source_citation": "STOPP v2",
            "human_message": "flagged for review",
        }],
        "audit_log": [{
            "rule_id": "STOPP-D5", "scope": ["diazepam"], "findings_raised": 1, "duration_ms": 0.2,
        }],
        "proposals": [{"id": "p1", "created_at": NOW, "changes": [{
            "id": "c1", "drug_ref": "diazepam", "action": "reduce", "from": "5mg", "to": "2mg",
            "reason": "fall",
        }]}],
        "ledger": [{"change_ref": "c1", "overrides": ["psychiatry"], "rationale": "fall risk"}],
        "coverage": {"insomnia": True},
        "revision_count": 1,
        "cost_ledger": [
            {"node": "mediate", "prompt_tokens": 9, "completion_tokens": 4, "cost_usd": 0.1},
        ],
        "cost_ceiling": 5.0,
        "timing": [{"node": "mediate", "started_at": NOW, "ended_at": NOW, "duration_ms": 1.0}],
        "awaiting_signoff": {"proposal_ref": "p1", "requested_at": NOW, "status": "pending"},
    })


def fields(state: ConsultState) -> dict[str, Any]:
    """The form LangGraph saves: each field on its own, models kept as models."""
    return {name: getattr(state, name) for name in ConsultState.model_fields}


def models_within(annotation: Any) -> Iterator[type[BaseModel]]:
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        yield annotation
        for field in annotation.model_fields.values():
            yield from models_within(field.annotation)
    for argument in get_args(annotation):
        yield from models_within(argument)


@pytest.fixture
def serializer() -> JsonPlusSerializer:
    return JsonPlusSerializer(allowed_msgpack_modules=_ALLOWED_MSGPACK_MODULES)


def test_every_model_in_the_state_is_registered() -> None:
    assert set(models_within(ConsultState)) == set(_ALLOWED_MSGPACK_MODULES)


def test_every_model_survives_saving_and_loading(serializer: JsonPlusSerializer) -> None:
    saved = fields(full_state())
    assert serializer.loads_typed(serializer.dumps_typed(saved)) == saved


def test_state_saved_earlier_still_loads(serializer: JsonPlusSerializer) -> None:
    loaded = serializer.loads_typed(("msgpack", SAVED.read_bytes()))
    assert loaded == fields(full_state())


def test_a_saved_consultation_resumes_after_a_restart(
    migrated_database: str, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("DATABASE_URL_POOLED", migrated_database)
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    config: Any = {"configurable": {"thread_id": "consult-test"}}
    state = full_state()

    async def save() -> None:
        async with open_checkpointer() as checkpointer:
            await build_graph(checkpointer).aupdate_state(config, fields(state), as_node="mediate")

    async def reload_and_reject() -> tuple[Any, Any]:
        async with open_checkpointer() as checkpointer:
            graph = build_graph(checkpointer)
            before = await graph.aget_state(config)
            await graph.ainvoke(None, config)
            # A rejection writes no report, so nothing here calls a model.
            await graph.ainvoke(Command(resume={"approved": False}), config)
            return before, await graph.aget_state(config)

    asyncio.run(save())
    before, after = asyncio.run(reload_and_reject())
    assert before.values == fields(state)
    assert before.next == ("signoff",)
    assert after.values["status"] == "escalated"
    assert after.values["proposals"] == state.proposals
    assert "from checkpoint" not in caplog.text
    assert "Blocked deserialization" not in caplog.text
