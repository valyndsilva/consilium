"""Patient G, NSAID in reduced kidney function, cascade to a second antihypertensive:
2 drugs, 2 specialties, 2 planted findings.

See fixtures/README.md for what was planted and why.
"""

from datetime import date

from api.graph.state import (
    Condition,
    ConditionRef,
    DrugEntry,
    DrugRef,
    IndicationRef,
    Patient,
    SpecialtyId,
)

REFERENCE_DATE = date(2026, 6, 1)


def patient_g() -> tuple[Patient, list[DrugEntry], date]:
    conditions = [
        Condition(id=ConditionRef("g-osteoarthritis"), name="osteoarthritis", active=True),
        Condition(id=ConditionRef("g-hypertension"), name="hypertension", active=True),
    ]
    patient = Patient(
        age=76, sex="female", weight_kg=65.0,
        egfr=45.0, egfr_measured_at=date(2026, 5, 22),
        conditions=conditions,
        events=[],
        labs={},
    )
    regimen = [
        DrugEntry(id=DrugRef("g-ibuprofen"), substance="ibuprofen", dose=400, unit="mg",
                  frequency="three times daily", route="oral", started=date(2020, 1, 1),
                  prescriber_specialty=SpecialtyId("rheumatology"), indication_ref=IndicationRef("g-osteoarthritis")),
        DrugEntry(id=DrugRef("g-amlodipine"), substance="amlodipine", dose=5, unit="mg",
                  frequency="once daily", route="oral", started=date(2021, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=IndicationRef("g-hypertension")),
    ]
    return patient, regimen, REFERENCE_DATE
