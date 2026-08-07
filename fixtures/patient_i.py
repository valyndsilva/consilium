"""Patient I, clean: 4 drugs, 2 specialties, zero findings.

Proves the auditor does not over-flag on a well-matched, unremarkable regimen,
at a larger scale than patient C. See fixtures/README.md for detail.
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
        Condition(id=ConditionRef("i-hyperlipidemia"), name="hyperlipidemia", active=True),
        Condition(id=ConditionRef("i-hypothyroid"), name="hypothyroidism", active=True),
        Condition(id=ConditionRef("i-t2dm"), name="type 2 diabetes", active=True),
    ]
    patient = Patient(
        age=68, sex="male", weight_kg=80.0,
        egfr=85.0, egfr_measured_at=date(2026, 5, 15),
        conditions=conditions,
        events=[],
        labs={},
    )
    regimen = [
        DrugEntry(id=DrugRef("i-lisinopril"), substance="lisinopril", dose=10, unit="mg",
                  frequency="once daily", route="oral", started=date(2018, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=IndicationRef("i-hypertension")),
        DrugEntry(id=DrugRef("i-atorvastatin"), substance="atorvastatin", dose=20, unit="mg",
                  frequency="once daily", route="oral", started=date(2019, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=IndicationRef("i-hyperlipidemia")),
        DrugEntry(id=DrugRef("i-levothyroxine"), substance="levothyroxine", dose=75, unit="mcg",
                  frequency="once daily", route="oral", started=date(2015, 1, 1),
                  prescriber_specialty=SpecialtyId("endocrinology"), indication_ref=IndicationRef("i-hypothyroid")),
        DrugEntry(id=DrugRef("i-metformin"), substance="metformin", dose=500, unit="mg",
                  frequency="twice daily", route="oral", started=date(2017, 1, 1),
                  prescriber_specialty=SpecialtyId("endocrinology"), indication_ref=IndicationRef("i-t2dm")),
    ]
    return patient, regimen, REFERENCE_DATE
