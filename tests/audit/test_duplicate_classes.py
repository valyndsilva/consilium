from datetime import date

from api.audit.duplicate_classes import check_duplicate_classes
from api.graph.state import DrugEntry, DrugRef, Patient, SpecialtyId


def test_clean_regimen_raises_nothing(clean):
    patient, regimen = clean
    findings, run = check_duplicate_classes(patient, regimen)
    assert findings == []
    assert run.findings_raised == 0


def test_planted_regimen_catches_duplicate_ssri(planted):
    patient, regimen = planted
    findings, _ = check_duplicate_classes(patient, regimen)
    assert len(findings) == 1
    assert findings[0].rule_id == "duplicate-classes:ssri"
    assert set(findings[0].affected_drugs) == {DrugRef("drug-citalopram"), DrugRef("drug-sertraline")}


def test_single_drug_per_class_raises_nothing():
    patient = Patient(age=70, sex="male", weight_kg=75, egfr=90, egfr_measured_at=None,
                       conditions=[], events=[], labs={})
    regimen = [
        DrugEntry(id=DrugRef("a"), substance="citalopram", dose=20, unit="mg", frequency="once daily",
                  route="oral", started=date(2020, 1, 1), prescriber_specialty=SpecialtyId("psychiatry"),
                  indication_ref=None),
        DrugEntry(id=DrugRef("b"), substance="metformin", dose=500, unit="mg", frequency="twice daily",
                  route="oral", started=date(2020, 1, 1), prescriber_specialty=SpecialtyId("endocrinology"),
                  indication_ref=None),
    ]
    findings, _run = check_duplicate_classes(patient, regimen)
    assert findings == []
