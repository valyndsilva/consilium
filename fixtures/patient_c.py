"""Patient C, near-clean: 6 drugs, one minor finding. Proves no over-flagging.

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


def patient_c() -> tuple[Patient, list[DrugEntry], date]:
    conditions = [
        Condition(id=ConditionRef("c-gout"), name="gout", active=True),
        Condition(id=ConditionRef("c-afib"), name="atrial fibrillation", active=True),
        Condition(id=ConditionRef("c-hypothyroid"), name="hypothyroidism", active=True),
        Condition(id=ConditionRef("c-hypertension"), name="hypertension", active=True),
        Condition(id=ConditionRef("c-hyperlipidemia"), name="hyperlipidemia", active=True),
        Condition(id=ConditionRef("c-bph"), name="benign prostatic hyperplasia", active=True),
    ]
    patient = Patient(
        age=71, sex="male", weight_kg=82.0,
        egfr=65.0, egfr_measured_at=date(2026, 5, 15),
        conditions=conditions, events=[], labs={},
    )
    regimen = [
        DrugEntry(id=DrugRef("c-allopurinol"), substance="allopurinol", dose=100, unit="mg",
                  frequency="once daily", route="oral", started=date(2018, 1, 1),
                  prescriber_specialty=SpecialtyId("rheumatology"), indication_ref=IndicationRef("c-gout")),
        DrugEntry(id=DrugRef("c-warfarin"), substance="warfarin", dose=5, unit="mg",
                  frequency="once daily", route="oral", started=date(2017, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=IndicationRef("c-afib")),
        DrugEntry(id=DrugRef("c-levothyroxine"), substance="levothyroxine", dose=100, unit="mcg",
                  frequency="once daily", route="oral", started=date(2012, 1, 1),
                  prescriber_specialty=SpecialtyId("endocrinology"), indication_ref=IndicationRef("c-hypothyroid")),
        DrugEntry(id=DrugRef("c-lisinopril"), substance="lisinopril", dose=10, unit="mg",
                  frequency="once daily", route="oral", started=date(2015, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=IndicationRef("c-hypertension")),
        DrugEntry(id=DrugRef("c-atorvastatin"), substance="atorvastatin", dose=20, unit="mg",
                  frequency="once daily", route="oral", started=date(2016, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=IndicationRef("c-hyperlipidemia")),
        DrugEntry(id=DrugRef("c-tamsulosin"), substance="tamsulosin", dose=0.4, unit="mg",
                  frequency="once daily", route="oral", started=date(2020, 1, 1),
                  prescriber_specialty=SpecialtyId("urology"), indication_ref=IndicationRef("c-bph")),
    ]
    return patient, regimen, REFERENCE_DATE
