"""Patient D, renal impairment: 2 drugs, 2 specialties, 3 planted findings.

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


def patient_d() -> tuple[Patient, list[DrugEntry], date]:
    conditions = [
        Condition(id=ConditionRef("d-afib"), name="atrial fibrillation", active=True),
        Condition(id=ConditionRef("d-neuropathic-pain"), name="neuropathic pain", active=True),
    ]
    patient = Patient(
        age=84, sex="male", weight_kg=75.0,
        egfr=25.0, egfr_measured_at=date(2026, 5, 25),
        conditions=conditions,
        events=[],
        labs={},
    )
    regimen = [
        DrugEntry(id=DrugRef("d-digoxin"), substance="digoxin", dose=125, unit="mcg",
                  frequency="once daily", route="oral", started=date(2018, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=IndicationRef("d-afib")),
        DrugEntry(id=DrugRef("d-gabapentin"), substance="gabapentin", dose=300, unit="mg",
                  frequency="three times daily", route="oral", started=date(2020, 1, 1),
                  prescriber_specialty=SpecialtyId("neurology"), indication_ref=IndicationRef("d-neuropathic-pain")),
    ]
    return patient, regimen, REFERENCE_DATE
