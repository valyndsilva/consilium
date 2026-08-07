"""Patient E, duplicate sedatives after a fall: 4 drugs, 2 specialties, 5 planted findings.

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


def patient_e() -> tuple[Patient, list[DrugEntry], date]:
    conditions = [
        Condition(id=ConditionRef("e-anxiety"), name="generalized anxiety disorder", active=True),
        Condition(id=ConditionRef("e-insomnia"), name="insomnia", active=True),
        Condition(id=ConditionRef("e-depression"), name="depression", active=True),
        Condition(id=ConditionRef("e-hypertension"), name="hypertension", active=True),
    ]
    patient = Patient(
        age=81, sex="female", weight_kg=60.0,
        egfr=70.0, egfr_measured_at=date(2026, 5, 20),
        conditions=conditions,
        events=[ClinicalEvent(type="fall", occurred_at=date(2026, 5, 15), description="fall at home, no injury")],
        labs={},
    )
    regimen = [
        DrugEntry(id=DrugRef("e-diazepam"), substance="diazepam", dose=5, unit="mg",
                  frequency="at night", route="oral", started=date(2015, 1, 1),
                  prescriber_specialty=SpecialtyId("psychiatry"), indication_ref=IndicationRef("e-anxiety")),
        DrugEntry(id=DrugRef("e-lorazepam"), substance="lorazepam", dose=1, unit="mg",
                  frequency="twice daily", route="oral", started=date(2021, 1, 1),
                  prescriber_specialty=SpecialtyId("psychiatry"), indication_ref=IndicationRef("e-insomnia")),
        DrugEntry(id=DrugRef("e-amitriptyline"), substance="amitriptyline", dose=25, unit="mg",
                  frequency="at night", route="oral", started=date(2010, 1, 1),
                  prescriber_specialty=SpecialtyId("psychiatry"), indication_ref=IndicationRef("e-depression")),
        DrugEntry(id=DrugRef("e-lisinopril"), substance="lisinopril", dose=10, unit="mg",
                  frequency="once daily", route="oral", started=date(2016, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=IndicationRef("e-hypertension")),
    ]
    return patient, regimen, REFERENCE_DATE
