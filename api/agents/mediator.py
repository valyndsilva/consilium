"""Proposes a reduced regimen, resolving advocate conflicts.

Never decides whether a proposal is safe: the coverage floor is checked by
the auditor after the mediator proposes, not by the mediator itself.
"""

from datetime import UTC, datetime

from api.agents.groq import STRONG_MODEL, complete_json
from api.graph.state import (
    AdvocatePosition,
    ChangeRef,
    CostEntry,
    DrugEntry,
    DrugRef,
    Finding,
    Patient,
    Proposal,
    RegimenChange,
    SpecialtyId,
)

SCHEMA = {
    "type": "object",
    "properties": {
        "changes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "drug_id": {"type": "string"},
                    "action": {"type": "string", "enum": ["stop", "reduce", "substitute", "monitor"]},
                    "from_value": {"type": ["string", "null"]},
                    "to_value": {"type": ["string", "null"]},
                    "reason": {"type": "string"},
                    "overrides_specialty": {"type": ["string", "null"]},
                },
                "required": ["drug_id", "action", "from_value", "to_value", "reason", "overrides_specialty"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["changes"],
    "additionalProperties": False,
}

SYSTEM = (
    "You are mediating between specialists who each prescribed part of a "
    "patient's regimen without speaking to each other. You are given "
    "deterministic findings (interactions, renal risk, duplicate classes, "
    "anticholinergic burden, STOPP/START criteria, prescribing cascades) and "
    "each specialty's stated rationale and objections. Propose specific "
    "changes, stop, reduce, substitute or monitor, that address the "
    "findings. Every active condition must remain treated by something in "
    "the regimen after your changes: do not stop the only drug treating a "
    "condition without proposing a substitute. If a change contradicts a "
    "specialty's stated position, name that specialty in "
    "overrides_specialty; otherwise leave it null. Never invent a drug not "
    "in the regimen."
)


def _build_prompt(
    regimen: list[DrugEntry],
    findings: list[Finding],
    positions: dict[SpecialtyId, AdvocatePosition],
    previous_failure: str | None,
) -> str:
    drugs = "\n".join(f"- {d.id}: {d.substance} {d.dose}{d.unit} {d.frequency}" for d in regimen)
    finding_lines = "\n".join(
        f"- [{f.verdict}/{f.severity}] {f.rule_id}: {f.human_message} (drugs: {', '.join(f.affected_drugs)})"
        for f in findings
    ) or "none"
    position_lines = "\n".join(
        f"- {specialty}: {p.rationale} Objections if changed: {'; '.join(p.objections)}"
        for specialty, p in positions.items()
    ) or "none"
    prompt = (
        f"Regimen:\n{drugs}\n\nFindings:\n{finding_lines}\n\n"
        f"Specialty positions:\n{position_lines}"
    )
    if previous_failure:
        prompt += f"\n\nYour previous proposal was rejected: {previous_failure}. Revise it."
    return prompt


async def propose_regimen(
    patient: Patient,
    regimen: list[DrugEntry],
    findings: list[Finding],
    positions: dict[SpecialtyId, AdvocatePosition],
    api_key: str,
    proposal_id: str,
    previous_failure: str | None = None,
) -> tuple[Proposal, dict[str, str | None], CostEntry]:
    """Returns the proposal, a map of change_ref -> overridden specialty
    (None if the change overrides nothing) for the caller to build the
    trade-off ledger from, and this call's cost."""
    valid_drug_ids = {d.id for d in regimen}

    result = await complete_json(
        system=SYSTEM,
        user=_build_prompt(regimen, findings, positions, previous_failure),
        schema=SCHEMA,
        schema_name="proposal",
        api_key=api_key,
        model=STRONG_MODEL,
    )
    cost = CostEntry(
        node="mediate", prompt_tokens=result.prompt_tokens,
        completion_tokens=result.completion_tokens, cost_usd=result.cost_usd,
    )

    changes: list[RegimenChange] = []
    overrides: dict[str, str | None] = {}
    for i, row in enumerate(result.content["changes"]):
        if row["drug_id"] not in valid_drug_ids:
            continue
        change_id = ChangeRef(f"{proposal_id}-change-{i + 1}")
        changes.append(
            RegimenChange(
                id=change_id,
                drug_ref=DrugRef(row["drug_id"]),
                action=row["action"],
                from_=row["from_value"],
                to=row["to_value"],
                reason=row["reason"],
            )
        )
        overrides[change_id] = row["overrides_specialty"]

    proposal = Proposal(id=proposal_id, changes=changes, created_at=datetime.now(UTC))
    return proposal, overrides, cost
