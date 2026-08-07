"""Patient H, antiemetic-induced parkinsonism treated as new disease: 2 drugs,
2 specialties, 1 planted finding.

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


def patient_h() -> tuple[Patient, list[DrugEntry], date]:
    conditions = [
        Condition(id=ConditionRef("h-gastroparesis"), name="gastroparesis", active=True),
        Condition(id=ConditionRef("h-parkinsons"), name="Parkinson's disease", active=True),
    ]
    patient = Patient(
        age=79, sex="male", weight_kg=72.0,
        egfr=68.0, egfr_measured_at=date(2026, 5, 19),
        conditions=conditions,
        events=[],
        labs={},
    )
    regimen = [
        DrugEntry(id=DrugRef("h-metoclopramide"), substance="metoclopramide", dose=10, unit="mg",
                  frequency="three times daily", route="oral", started=date(2019, 1, 1),
                  prescriber_specialty=SpecialtyId("gastroenterology"), indication_ref=IndicationRef("h-gastroparesis")),
        DrugEntry(id=DrugRef("h-levodopa"), substance="levodopa-carbidopa", dose=100, unit="mg",
                  frequency="three times daily", route="oral", started=date(2022, 1, 1),
                  prescriber_specialty=SpecialtyId("neurology"), indication_ref=IndicationRef("h-parkinsons")),
    ]
    return patient, regimen, REFERENCE_DATE
