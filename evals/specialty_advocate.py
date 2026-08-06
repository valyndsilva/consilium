"""Eval fixtures for the specialty advocate. Not unit tests: checks
properties of live output, not exact values.
Run: uv run python -m evals.specialty_advocate
"""

import asyncio
import os

from api.agents.indication_mapper import map_indications
from api.agents.specialty_advocate import specialty_advocate
from api.graph.state import SpecialtyId
from fixtures.patient_a import patient_a


async def eval_defends_only_own_drugs(groq_key: str, voyage_key: str, db_url: str) -> tuple[bool, str]:
    patient, regimen, _ = patient_a()
    mappings, _cost = await map_indications(patient, regimen, groq_key)
    position, _cost = await specialty_advocate(
        SpecialtyId("cardiology"), patient, regimen, mappings, groq_key, voyage_key, db_url
    )
    own_ids = {d.id for d in regimen if d.prescriber_specialty == "cardiology"}
    ok = set(position.defended) == own_ids
    return ok, f"defended {position.defended}, expected {own_ids}"


async def eval_objections_are_compact(groq_key: str, voyage_key: str, db_url: str) -> tuple[bool, str]:
    patient, regimen, _ = patient_a()
    mappings, _cost = await map_indications(patient, regimen, groq_key)
    position, _cost = await specialty_advocate(
        SpecialtyId("psychiatry"), patient, regimen, mappings, groq_key, voyage_key, db_url
    )
    too_long = [o for o in position.objections if len(o) > 200]
    return len(too_long) == 0, f"{len(too_long)} objections over 200 chars (not compact)"


async def eval_cites_real_guideline_refs(groq_key: str, voyage_key: str, db_url: str) -> tuple[bool, str]:
    from data.guidelines import GUIDELINE_EXCERPTS

    valid_ids = {e.id for e in GUIDELINE_EXCERPTS}
    patient, regimen, _ = patient_a()
    mappings, _cost = await map_indications(patient, regimen, groq_key)
    position, _cost = await specialty_advocate(
        SpecialtyId("rheumatology"), patient, regimen, mappings, groq_key, voyage_key, db_url
    )
    bad = [r for r in position.guideline_refs if r not in valid_ids]
    return len(bad) == 0, f"{len(bad)} guideline_refs don't resolve to a real corpus entry"


EVALS = [eval_defends_only_own_drugs, eval_objections_are_compact, eval_cites_real_guideline_refs]


async def main() -> None:
    groq_key = os.environ["GROQ_API_KEY"]
    voyage_key = os.environ["VOYAGE_AI_API_KEY"]
    db_url = os.environ["DATABASE_URL_DIRECT"]
    for eval_fn in EVALS:
        ok, detail = await eval_fn(groq_key, voyage_key, db_url)
        marker = "PASS" if ok else "FAIL"
        print(f"[{marker}] {eval_fn.__name__}: {detail}")


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()
    asyncio.run(main())
