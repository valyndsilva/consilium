"""Patient F, antipsychotic and undocumented long-term PPI: 2 drugs, 2 specialties,
2 planted findings.

See fixtures/README.md for what was planted and why.
"""

from datetime import date

from api.graph.state import (
    ClinicalEvent,
    Condition,
    ConditionRef,
    DrugEntry,
    DrugRef,
    IndicationRef,
    Patient,
    SpecialtyId,
)

REFERENCE_DATE = date(2026, 6, 1)


def patient_f() -> tuple[Patient, list[DrugEntry], date]:
    conditions = [
        Condition(id=ConditionRef("f-bpsd"), name="behavioural disturbance in dementia", active=True),
    ]
    patient = Patient(
        age=88, sex="male", weight_kg=70.0,
        egfr=65.0, egfr_measured_at=date(2026, 5, 18),
        conditions=conditions,
        events=[ClinicalEvent(type="fall", occurred_at=date(2026, 5, 12), description="fall in the bathroom")],
        labs={},
    )
    regimen = [
        DrugEntry(id=DrugRef("f-quetiapine"), substance="quetiapine", dose=25, unit="mg",
                  frequency="at night", route="oral", started=date(2023, 1, 1),
                  prescriber_specialty=SpecialtyId("psychiatry"), indication_ref=IndicationRef("f-bpsd")),
        DrugEntry(id=DrugRef("f-omeprazole"), substance="omeprazole", dose=20, unit="mg",
                  frequency="once daily", route="oral", started=date(2015, 1, 1),
                  prescriber_specialty=SpecialtyId("gastroenterology"), indication_ref=None),
    ]
    return patient, regimen, REFERENCE_DATE
