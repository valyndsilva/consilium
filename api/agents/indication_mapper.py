"""Links drugs to conditions, flags drugs with no documented indication.

Never produces a Finding: no LLM in this codebase produces a verdict. Output
is IndicationMapping, context handed to advocates and to the coverage
picture, not an audited flag.
"""

from api.agents.groq import FAST_MODEL, complete_json
from api.graph.state import (
    ConditionRef,
    CostEntry,
    DrugEntry,
    DrugRef,
    IndicationMapping,
    Patient,
)

SCHEMA = {
    "type": "object",
    "properties": {
        "mappings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "drug_id": {"type": "string"},
                    "condition_id": {"type": ["string", "null"]},
                    "rationale": {"type": "string"},
                },
                "required": ["drug_id", "condition_id", "rationale"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["mappings"],
    "additionalProperties": False,
}

SYSTEM = (
    "You are a clinical pharmacist reviewing a medication regimen. For each "
    "drug, decide which of the patient's active conditions it most plausibly "
    "treats, using standard prescribing knowledge. If no condition on the "
    "list is a plausible indication for the drug, set condition_id to null "
    "and say so in the rationale. Never invent a condition not on the list."
)


def _build_prompt(patient: Patient, regimen: list[DrugEntry]) -> str:
    conditions = "\n".join(f"- {c.id}: {c.name}" for c in patient.conditions if c.active)
    drugs = "\n".join(f"- {d.id}: {d.substance} {d.dose}{d.unit} {d.frequency}" for d in regimen)
    return f"Active conditions:\n{conditions}\n\nMedications:\n{drugs}"


async def map_indications(
    patient: Patient, regimen: list[DrugEntry], api_key: str
) -> tuple[list[IndicationMapping], CostEntry | None]:
    if not regimen:
        return [], None
    result = await complete_json(
        system=SYSTEM,
        user=_build_prompt(patient, regimen),
        schema=SCHEMA,
        schema_name="indication_mappings",
        api_key=api_key,
        model=FAST_MODEL,
    )
    cost = CostEntry(
        node="map_indications", prompt_tokens=result.prompt_tokens,
        completion_tokens=result.completion_tokens, cost_usd=result.cost_usd,
    )
    valid_drug_ids = {d.id for d in regimen}
    valid_condition_ids = {c.id for c in patient.conditions}
    mappings = []
    for row in result.content["mappings"]:
        drug_id = row["drug_id"]
        condition_id = row["condition_id"]
        if drug_id not in valid_drug_ids:
            continue
        if condition_id is not None and condition_id not in valid_condition_ids:
            condition_id = None
        mappings.append(
            IndicationMapping(
                drug_ref=DrugRef(drug_id),
                condition_ref=ConditionRef(condition_id) if condition_id else None,
                rationale=row["rationale"],
            )
        )
    return mappings, cost
