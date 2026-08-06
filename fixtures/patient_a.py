"""Patient A, moderate: 9 drugs, 3 specialties, 4 planted findings.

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


def patient_a() -> tuple[Patient, list[DrugEntry], date]:
    conditions = [
        Condition(id=ConditionRef("a-hypertension"), name="hypertension", active=True),
        Condition(id=ConditionRef("a-hyperlipidemia"), name="hyperlipidemia", active=True),
        Condition(id=ConditionRef("a-depression"), name="depression", active=True),
        Condition(id=ConditionRef("a-anxiety"), name="generalized anxiety disorder", active=True),
        Condition(id=ConditionRef("a-osteoarthritis"), name="osteoarthritis", active=True),
        Condition(id=ConditionRef("a-gout"), name="gout", active=True),
        Condition(id=ConditionRef("a-pmr"), name="polymyalgia rheumatica", active=True),
    ]
    patient = Patient(
        age=79, sex="female", weight_kg=68.0,
        egfr=70.0, egfr_measured_at=date(2026, 5, 20),
        conditions=conditions,
        events=[ClinicalEvent(type="fall", occurred_at=date(2026, 5, 10), description="fall at home, no injury")],
        labs={},
    )
    regimen = [
        DrugEntry(id=DrugRef("a-furosemide"), substance="furosemide", dose=40, unit="mg",
                  frequency="once daily", route="oral", started=date(2010, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=None),
        DrugEntry(id=DrugRef("a-amlodipine"), substance="amlodipine", dose=5, unit="mg",
                  frequency="once daily", route="oral", started=date(2015, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=IndicationRef("a-hypertension")),
        DrugEntry(id=DrugRef("a-atorvastatin"), substance="atorvastatin", dose=20, unit="mg",
                  frequency="once daily", route="oral", started=date(2016, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=IndicationRef("a-hyperlipidemia")),
        DrugEntry(id=DrugRef("a-citalopram"), substance="citalopram", dose=20, unit="mg",
                  frequency="once daily", route="oral", started=date(2018, 1, 1),
                  prescriber_specialty=SpecialtyId("psychiatry"), indication_ref=IndicationRef("a-depression")),
        DrugEntry(id=DrugRef("a-sertraline"), substance="sertraline", dose=50, unit="mg",
                  frequency="once daily", route="oral", started=date(2023, 6, 1),
                  prescriber_specialty=SpecialtyId("psychiatry"), indication_ref=IndicationRef("a-depression")),
        DrugEntry(id=DrugRef("a-diazepam"), substance="diazepam", dose=5, unit="mg",
                  frequency="at night", route="oral", started=date(2012, 1, 1),
                  prescriber_specialty=SpecialtyId("psychiatry"), indication_ref=IndicationRef("a-anxiety")),
        DrugEntry(id=DrugRef("a-ibuprofen"), substance="ibuprofen", dose=400, unit="mg",
                  frequency="three times daily", route="oral", started=date(2026, 1, 1),
                  prescriber_specialty=SpecialtyId("rheumatology"), indication_ref=IndicationRef("a-osteoarthritis")),
        DrugEntry(id=DrugRef("a-allopurinol"), substance="allopurinol", dose=100, unit="mg",
                  frequency="once daily", route="oral", started=date(2019, 1, 1),
                  prescriber_specialty=SpecialtyId("rheumatology"), indication_ref=IndicationRef("a-gout")),
        DrugEntry(id=DrugRef("a-prednisone"), substance="prednisone", dose=5, unit="mg",
                  frequency="once daily", route="oral", started=date(2024, 1, 1),
                  prescriber_specialty=SpecialtyId("rheumatology"), indication_ref=IndicationRef("a-pmr")),
    ]
    return patient, regimen, REFERENCE_DATE
