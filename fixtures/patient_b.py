"""Patient B, complex: 14 drugs, 5 specialties, cascade plus interaction plus
renal issue, one finding undeterminable without a missing lab value.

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


def patient_b() -> tuple[Patient, list[DrugEntry], date]:
    conditions = [
        Condition(id=ConditionRef("b-afib"), name="atrial fibrillation", active=True),
        Condition(id=ConditionRef("b-hf"), name="heart failure", active=True),
        Condition(id=ConditionRef("b-hyperlipidemia"), name="hyperlipidemia", active=True),
        Condition(id=ConditionRef("b-hypothyroid"), name="hypothyroidism", active=True),
        Condition(id=ConditionRef("b-t2dm"), name="type 2 diabetes", active=True),
        Condition(id=ConditionRef("b-depression"), name="depression", active=True),
        Condition(id=ConditionRef("b-bpsd"), name="behavioural disturbance in dementia", active=True),
        Condition(id=ConditionRef("b-anxiety"), name="generalized anxiety disorder", active=True),
        Condition(id=ConditionRef("b-parkinsons"), name="Parkinson's disease", active=True),
        Condition(id=ConditionRef("b-urinary"), name="urinary incontinence", active=True),
        Condition(id=ConditionRef("b-bph"), name="benign prostatic hyperplasia", active=True),
        Condition(id=ConditionRef("b-cognitive"), name="mild cognitive impairment", active=True),
    ]
    patient = Patient(
        age=87, sex="male", weight_kg=71.0,
        egfr=None, egfr_measured_at=None,
        conditions=conditions, events=[], labs={},
    )
    regimen = [
        DrugEntry(id=DrugRef("b-digoxin"), substance="digoxin", dose=125, unit="mcg",
                  frequency="once daily", route="oral", started=date(2015, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=IndicationRef("b-hf")),
        DrugEntry(id=DrugRef("b-furosemide"), substance="furosemide", dose=40, unit="mg",
                  frequency="once daily", route="oral", started=date(2015, 3, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=IndicationRef("b-hf")),
        DrugEntry(id=DrugRef("b-warfarin"), substance="warfarin", dose=5, unit="mg",
                  frequency="once daily", route="oral", started=date(2014, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=IndicationRef("b-afib")),
        DrugEntry(id=DrugRef("b-atorvastatin"), substance="atorvastatin", dose=40, unit="mg",
                  frequency="once daily", route="oral", started=date(2013, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=IndicationRef("b-hyperlipidemia")),
        DrugEntry(id=DrugRef("b-levothyroxine"), substance="levothyroxine", dose=75, unit="mcg",
                  frequency="once daily", route="oral", started=date(2010, 1, 1),
                  prescriber_specialty=SpecialtyId("endocrinology"), indication_ref=IndicationRef("b-hypothyroid")),
        DrugEntry(id=DrugRef("b-glipizide"), substance="glipizide", dose=5, unit="mg",
                  frequency="once daily", route="oral", started=date(2017, 1, 1),
                  prescriber_specialty=SpecialtyId("endocrinology"), indication_ref=IndicationRef("b-t2dm")),
        DrugEntry(id=DrugRef("b-citalopram"), substance="citalopram", dose=20, unit="mg",
                  frequency="once daily", route="oral", started=date(2019, 1, 1),
                  prescriber_specialty=SpecialtyId("psychiatry"), indication_ref=IndicationRef("b-depression")),
        DrugEntry(id=DrugRef("b-quetiapine"), substance="quetiapine", dose=25, unit="mg",
                  frequency="at night", route="oral", started=date(2024, 1, 1),
                  prescriber_specialty=SpecialtyId("psychiatry"), indication_ref=IndicationRef("b-bpsd")),
        DrugEntry(id=DrugRef("b-amitriptyline"), substance="amitriptyline", dose=25, unit="mg",
                  frequency="at night", route="oral", started=date(2011, 1, 1),
                  prescriber_specialty=SpecialtyId("psychiatry"), indication_ref=None),
        DrugEntry(id=DrugRef("b-lorazepam"), substance="lorazepam", dose=1, unit="mg",
                  frequency="twice daily", route="oral", started=date(2020, 1, 1),
                  prescriber_specialty=SpecialtyId("psychiatry"), indication_ref=None),
        DrugEntry(id=DrugRef("b-donepezil"), substance="donepezil", dose=10, unit="mg",
                  frequency="once daily", route="oral", started=date(2025, 6, 1),
                  prescriber_specialty=SpecialtyId("neurology"), indication_ref=None),
        DrugEntry(id=DrugRef("b-levodopa"), substance="levodopa-carbidopa", dose=100, unit="mg",
                  frequency="three times daily", route="oral", started=date(2021, 1, 1),
                  prescriber_specialty=SpecialtyId("neurology"), indication_ref=IndicationRef("b-parkinsons")),
        DrugEntry(id=DrugRef("b-oxybutynin"), substance="oxybutynin", dose=5, unit="mg",
                  frequency="twice daily", route="oral", started=date(2023, 1, 1),
                  prescriber_specialty=SpecialtyId("urology"), indication_ref=IndicationRef("b-urinary")),
        DrugEntry(id=DrugRef("b-tamsulosin"), substance="tamsulosin", dose=0.4, unit="mg",
                  frequency="once daily", route="oral", started=date(2018, 1, 1),
                  prescriber_specialty=SpecialtyId("urology"), indication_ref=IndicationRef("b-bph")),
    ]
    return patient, regimen, REFERENCE_DATE
