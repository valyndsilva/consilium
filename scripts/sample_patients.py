"""Two hand-authored patients for phase 2's own tests and CLI demo.

Not the phase 3 fixture deliverable: these exist only to prove the seven
checks work, and are deliberately dense rather than narratively realistic.
Phase 3 builds the documented, narrative fixture patients in fixtures/.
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


def planted_conflicts_patient() -> tuple[Patient, list[DrugEntry]]:
    """Deliberately hits all seven checks at least once."""
    conditions = [
        Condition(id=ConditionRef("cond-t2dm"), name="type 2 diabetes", active=True),
        Condition(id=ConditionRef("cond-depression"), name="depression", active=True),
        Condition(id=ConditionRef("cond-pain"), name="osteoarthritis", active=True),
        Condition(id=ConditionRef("cond-afib"), name="atrial fibrillation", active=True),
        Condition(id=ConditionRef("cond-urinary"), name="urinary incontinence", active=True),
        Condition(id=ConditionRef("cond-cognitive"), name="mild cognitive impairment", active=True),
    ]
    patient = Patient(
        age=84, sex="female", weight_kg=58.0,
        egfr=25.0, egfr_measured_at=date(2026, 5, 20),
        conditions=conditions,
        events=[
            ClinicalEvent(type="fall", occurred_at=date(2026, 5, 15), description="fall at home, no injury"),
        ],
        labs={},
    )
    regimen = [
        DrugEntry(id=DrugRef("drug-metformin"), substance="metformin", dose=1000, unit="mg",
                  frequency="twice daily", route="oral", started=date(2020, 1, 1),
                  prescriber_specialty=SpecialtyId("endocrinology"), indication_ref=IndicationRef("cond-t2dm")),
        DrugEntry(id=DrugRef("drug-gabapentin"), substance="gabapentin", dose=300, unit="mg",
                  frequency="three times daily", route="oral", started=date(2021, 1, 1),
                  prescriber_specialty=SpecialtyId("neurology"), indication_ref=None),
        DrugEntry(id=DrugRef("drug-citalopram"), substance="citalopram", dose=20, unit="mg",
                  frequency="once daily", route="oral", started=date(2022, 3, 1),
                  prescriber_specialty=SpecialtyId("psychiatry"), indication_ref=IndicationRef("cond-depression")),
        DrugEntry(id=DrugRef("drug-sertraline"), substance="sertraline", dose=50, unit="mg",
                  frequency="once daily", route="oral", started=date(2024, 8, 1),
                  prescriber_specialty=SpecialtyId("psychiatry"), indication_ref=IndicationRef("cond-depression")),
        DrugEntry(id=DrugRef("drug-tramadol"), substance="tramadol", dose=50, unit="mg",
                  frequency="as needed", route="oral", started=date(2025, 2, 1),
                  prescriber_specialty=SpecialtyId("pain-management"), indication_ref=IndicationRef("cond-pain")),
        DrugEntry(id=DrugRef("drug-diazepam"), substance="diazepam", dose=5, unit="mg",
                  frequency="at night", route="oral", started=date(2020, 6, 1),
                  prescriber_specialty=SpecialtyId("psychiatry"), indication_ref=None),
        DrugEntry(id=DrugRef("drug-amitriptyline"), substance="amitriptyline", dose=25, unit="mg",
                  frequency="at night", route="oral", started=date(2019, 1, 1),
                  prescriber_specialty=SpecialtyId("psychiatry"), indication_ref=None),
        DrugEntry(id=DrugRef("drug-oxybutynin"), substance="oxybutynin", dose=5, unit="mg",
                  frequency="twice daily", route="oral", started=date(2023, 1, 1),
                  prescriber_specialty=SpecialtyId("urology"), indication_ref=IndicationRef("cond-urinary")),
        DrugEntry(id=DrugRef("drug-metoclopramide"), substance="metoclopramide", dose=10, unit="mg",
                  frequency="three times daily", route="oral", started=date(2025, 3, 1),
                  prescriber_specialty=SpecialtyId("gastroenterology"), indication_ref=None),
        DrugEntry(id=DrugRef("drug-levodopa"), substance="levodopa-carbidopa", dose=100, unit="mg",
                  frequency="three times daily", route="oral", started=date(2025, 6, 1),
                  prescriber_specialty=SpecialtyId("neurology"), indication_ref=None),
        DrugEntry(id=DrugRef("drug-omeprazole"), substance="omeprazole", dose=20, unit="mg",
                  frequency="once daily", route="oral", started=date(2025, 1, 1),
                  prescriber_specialty=SpecialtyId("gastroenterology"), indication_ref=None),
        DrugEntry(id=DrugRef("drug-furosemide"), substance="furosemide", dose=40, unit="mg",
                  frequency="once daily", route="oral", started=date(2021, 5, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=None),
        DrugEntry(id=DrugRef("drug-ibuprofen"), substance="ibuprofen", dose=400, unit="mg",
                  frequency="three times daily", route="oral", started=date(2026, 1, 1),
                  prescriber_specialty=SpecialtyId("rheumatology"), indication_ref=IndicationRef("cond-pain")),
    ]
    return patient, regimen


def clean_patient() -> tuple[Patient, list[DrugEntry]]:
    """No planted conflicts. The auditor should raise nothing."""
    conditions = [
        Condition(id=ConditionRef("cond-htn"), name="hypertension", active=True),
        Condition(id=ConditionRef("cond-t2dm"), name="type 2 diabetes", active=True),
    ]
    patient = Patient(
        age=68, sex="male", weight_kg=80.0,
        egfr=90.0, egfr_measured_at=date(2026, 5, 1),
        conditions=conditions, events=[], labs={},
    )
    regimen = [
        DrugEntry(id=DrugRef("drug-amlodipine"), substance="amlodipine", dose=5, unit="mg",
                  frequency="once daily", route="oral", started=date(2018, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=IndicationRef("cond-htn")),
        DrugEntry(id=DrugRef("drug-metformin"), substance="metformin", dose=500, unit="mg",
                  frequency="twice daily", route="oral", started=date(2019, 1, 1),
                  prescriber_specialty=SpecialtyId("endocrinology"), indication_ref=IndicationRef("cond-t2dm")),
    ]
    return patient, regimen
