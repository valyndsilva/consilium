"""Single-agent baseline for the phase 6 eval harness, not part of the
consult graph and never invoked by it.

Given the patient's entire profile and full regimen in one call, no isolated
context and no deterministic auditor behind it. This deliberately produces a
BaselineConcern, never a Finding: a Finding is a claim the auditor can back
with a citation and a rule id, and a single LLM pass reading everything at
once has neither. Comparing its concerns against the auditor's findings is
the whole point, so the two must stay visibly different shapes.
"""

from pydantic import BaseModel

from api.agents.groq import STRONG_MODEL, complete_json
from api.graph.state import CostEntry, DrugEntry, Patient

SCHEMA = {
    "type": "object",
    "properties": {
        "concerns": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "drugs": {"type": "array", "items": {"type": "string"}},
                    "concern": {"type": "string"},
                },
                "required": ["drugs", "concern"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["concerns"],
    "additionalProperties": False,
}

SYSTEM = (
    "You are a single reviewer given a patient's complete profile and full "
    "medication list at once, with no other specialists to consult. Flag "
    "any medication safety concerns you notice: interactions, duplicated "
    "therapy, renal dosing risk given the recorded eGFR, falls risk, "
    "anticholinergic burden, prescribing cascades, or anything else "
    "concerning about the regimen as a whole. Name the specific drugs "
    "involved in each concern using their given ids. Only raise concerns "
    "grounded in the patient data and regimen actually provided."
)


class BaselineConcern(BaseModel):
    drugs: list[str]
    concern: str


def _build_prompt(patient: Patient, regimen: list[DrugEntry]) -> str:
    conditions = "\n".join(f"- {c.name}" for c in patient.conditions if c.active) or "none recorded"
    events = "\n".join(f"- {e.type} on {e.occurred_at}: {e.description}" for e in patient.events) or "none recorded"
    drugs = "\n".join(
        f"- {d.id}: {d.substance} {d.dose}{d.unit} {d.frequency}, started {d.started}, "
        f"prescribed by {d.prescriber_specialty}"
        for d in regimen
    )
    egfr = f"{patient.egfr} mL/min/1.73m2" if patient.egfr is not None else "not recorded"
    return (
        f"Patient: age {patient.age}, {patient.sex}, weight {patient.weight_kg}kg, eGFR {egfr}\n\n"
        f"Active conditions:\n{conditions}\n\nRecent events:\n{events}\n\nFull medication list:\n{drugs}"
    )


async def baseline_review(
    patient: Patient, regimen: list[DrugEntry], api_key: str
) -> tuple[list[BaselineConcern], CostEntry]:
    result = await complete_json(
        system=SYSTEM,
        user=_build_prompt(patient, regimen),
        schema=SCHEMA,
        schema_name="baseline_review",
        api_key=api_key,
        model=STRONG_MODEL,
    )
    cost = CostEntry(
        node="baseline_review", prompt_tokens=result.prompt_tokens,
        completion_tokens=result.completion_tokens, cost_usd=result.cost_usd,
    )
    valid_drug_ids = {d.id for d in regimen}
    concerns = [
        BaselineConcern(
            drugs=[d for d in row["drugs"] if d in valid_drug_ids],
            concern=row["concern"],
        )
        for row in result.content["concerns"]
    ]
    return concerns, cost
