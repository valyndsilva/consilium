"""Eval fixtures for the indication mapper. Not unit tests: LLM output
varies run to run, so these check properties of the output, not exact
values. Run: uv run python -m evals.indication_mapper
"""

import asyncio
import os

from api.agents.indication_mapper import map_indications
from fixtures.patient_a import patient_a
from fixtures.patient_b import patient_b


async def eval_every_drug_gets_a_mapping(api_key: str) -> tuple[bool, str]:
    patient, regimen, _ = patient_a()
    mappings, _cost = await map_indications(patient, regimen, api_key)
    mapped_ids = {m.drug_ref for m in mappings}
    regimen_ids = {d.id for d in regimen}
    ok = mapped_ids == regimen_ids
    return ok, f"mapped {len(mapped_ids)}/{len(regimen_ids)} drugs"


async def eval_condition_refs_resolve(api_key: str) -> tuple[bool, str]:
    patient, regimen, _ = patient_b()
    mappings, _cost = await map_indications(patient, regimen, api_key)
    valid_conditions = {c.id for c in patient.conditions}
    bad = [m for m in mappings if m.condition_ref is not None and m.condition_ref not in valid_conditions]
    return len(bad) == 0, f"{len(bad)} mappings reference a condition not on the patient's list"


async def eval_documented_indication_flagged(api_key: str) -> tuple[bool, str]:
    """furosemide in patient A has no indication_ref by design (STOPP-B
    narrative). A reasonable mapper should either infer a plausible one or
    say it found none; it should never silently omit the drug."""
    patient, regimen, _ = patient_a()
    mappings, _cost = await map_indications(patient, regimen, api_key)
    furosemide = next((m for m in mappings if m.drug_ref == "a-furosemide"), None)
    return furosemide is not None, "furosemide present in mapper output"


EVALS = [eval_every_drug_gets_a_mapping, eval_condition_refs_resolve, eval_documented_indication_flagged]


async def main() -> None:
    api_key = os.environ["GROQ_API_KEY"]
    for eval_fn in EVALS:
        ok, detail = await eval_fn(api_key)
        marker = "PASS" if ok else "FAIL"
        print(f"[{marker}] {eval_fn.__name__}: {detail}")


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()
    asyncio.run(main())
