"""Patient I, calcium channel blocker oedema treated with a diuretic: 2 drugs,
1 specialty, 2 planted findings.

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


def patient_i() -> tuple[Patient, list[DrugEntry], date]:
    conditions = [
        Condition(id=ConditionRef("i-hypertension"), name="hypertension", active=True),
    ]
    patient = Patient(
        age=82, sex="female", weight_kg=66.0,
        egfr=72.0, egfr_measured_at=date(2026, 5, 21),
        conditions=conditions,
        events=[],
        labs={},
    )
    regimen = [
        DrugEntry(id=DrugRef("i-amlodipine"), substance="amlodipine", dose=10, unit="mg",
                  frequency="once daily", route="oral", started=date(2018, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=IndicationRef("i-hypertension")),
        DrugEntry(id=DrugRef("i-furosemide"), substance="furosemide", dose=20, unit="mg",
                  frequency="once daily", route="oral", started=date(2022, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=None),
    ]
    return patient, regimen, REFERENCE_DATE
