"""One instance per specialty present in the regimen, instantiated
dynamically. Isolated context: each advocate sees only its own drugs and the
conditions those drugs plausibly treat, never the full patient profile and
never another advocate's reasoning.
"""

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from api.agents.groq import FAST_MODEL, complete_json
from api.graph.state import (
    AdvocatePosition,
    CostEntry,
    DrugEntry,
    DrugRef,
    IndicationMapping,
    Patient,
    SpecialtyId,
)
from api.retrieval.search import search_guidelines

SCHEMA = {
    "type": "object",
    "properties": {
        "rationale": {"type": "string"},
        "objections": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["rationale", "objections"],
    "additionalProperties": False,
}

SYSTEM = (
    "You are a specialist defending the medications you prescribed. You see "
    "only your own drugs and the reason each was likely started, never the "
    "patient's full profile or other specialists' reasoning. Give a brief "
    "rationale for keeping your drugs as prescribed, and list any short, "
    "specific objections you would raise if asked to reduce or stop one, "
    "grounded in the guideline excerpts provided. Each objection is one "
    "compact sentence, not a paragraph."
)


def _isolated_context(
    specialty: SpecialtyId,
    regimen: list[DrugEntry],
    indication_mappings: list[IndicationMapping],
    age: int,
) -> tuple[list[DrugEntry], str]:
    own_drugs = [d for d in regimen if d.prescriber_specialty == specialty]
    own_drug_ids = {d.id for d in own_drugs}
    reasons = [m for m in indication_mappings if m.drug_ref in own_drug_ids]

    lines = [f"Patient age: {age}", "Your medications:"]
    for drug in own_drugs:
        lines.append(f"- {drug.substance} {drug.dose}{drug.unit} {drug.frequency}, started {drug.started}")
        reason = next((m for m in reasons if m.drug_ref == drug.id), None)
        if reason is not None:
            lines.append(f"  likely reason: {reason.rationale}")
    return own_drugs, "\n".join(lines)


async def specialty_advocate(
    specialty: SpecialtyId,
    patient: Patient,
    regimen: list[DrugEntry],
    indication_mappings: list[IndicationMapping],
    groq_api_key: str,
    voyage_api_key: str,
    database_url: str,
) -> tuple[AdvocatePosition, CostEntry]:
    own_drugs, context = _isolated_context(specialty, regimen, indication_mappings, patient.age)

    engine = create_async_engine(database_url.replace("postgresql://", "postgresql+psycopg://", 1))
    async with AsyncSession(engine) as session:
        excerpts = await search_guidelines(
            query=", ".join(d.substance for d in own_drugs),
            specialty=specialty,
            api_key=voyage_api_key,
            session=session,
            top_k=3,
        )
    await engine.dispose()

    guideline_text = "\n".join(f"- {e.text} ({e.source_citation})" for e in excerpts)
    user = f"{context}\n\nRelevant guideline excerpts:\n{guideline_text}"

    result = await complete_json(
        system=SYSTEM,
        user=user,
        schema=SCHEMA,
        schema_name="advocate_position",
        api_key=groq_api_key,
        model=FAST_MODEL,
    )

    position = AdvocatePosition(
        specialty=specialty,
        defended=[DrugRef(d.id) for d in own_drugs],
        rationale=result.content["rationale"],
        guideline_refs=[e.id for e in excerpts],
        objections=result.content["objections"],
    )
    cost = CostEntry(
        node=f"advocate:{specialty}", prompt_tokens=result.prompt_tokens,
        completion_tokens=result.completion_tokens, cost_usd=result.cost_usd,
    )
    return position, cost
