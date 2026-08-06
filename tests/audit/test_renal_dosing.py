from datetime import date

from api.audit.renal_dosing import check_renal_dosing
from api.graph.state import DrugEntry, DrugRef, Patient, SpecialtyId


def test_clean_regimen_raises_nothing(clean):
    patient, regimen = clean
    findings, run = check_renal_dosing(patient, regimen)
    assert findings == []
    assert run.findings_raised == 0


def test_planted_regimen_catches_contraindication(planted):
    patient, regimen = planted
    findings, _ = check_renal_dosing(patient, regimen)
    metformin = next(f for f in findings if "metformin" in f.rule_id)
    assert metformin.verdict == "fail"
    assert metformin.severity == "high"
    assert metformin.affected_drugs == [DrugRef("drug-metformin")]


def test_undetermined_when_egfr_missing():
    patient = Patient(age=80, sex="female", weight_kg=60, egfr=None, egfr_measured_at=None,
                       conditions=[], events=[], labs={})
    regimen = [
        DrugEntry(id=DrugRef("drug-1"), substance="metformin", dose=500, unit="mg",
                  frequency="twice daily", route="oral", started=date(2020, 1, 1),
                  prescriber_specialty=SpecialtyId("endocrinology"), indication_ref=None),
    ]
    findings, run = check_renal_dosing(patient, regimen)
    assert len(findings) == 1
    assert findings[0].verdict == "undetermined"
    assert findings[0].severity is None
    assert findings[0].missing_datum == "eGFR"
    assert run.findings_raised == 1


def test_normal_egfr_passes():
    patient = Patient(age=60, sex="male", weight_kg=80, egfr=90, egfr_measured_at=None,
                       conditions=[], events=[], labs={})
    regimen = [
        DrugEntry(id=DrugRef("drug-1"), substance="metformin", dose=500, unit="mg",
                  frequency="twice daily", route="oral", started=date(2020, 1, 1),
                  prescriber_specialty=SpecialtyId("endocrinology"), indication_ref=None),
    ]
    findings, run = check_renal_dosing(patient, regimen)
    assert findings == []
    assert run.findings_raised == 0
