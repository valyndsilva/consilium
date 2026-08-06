from datetime import date

from api.audit.prescribing_cascades import check_prescribing_cascades
from api.graph.state import DrugEntry, DrugRef, Patient, SpecialtyId


def test_clean_regimen_raises_nothing(clean):
    patient, regimen = clean
    findings, run = check_prescribing_cascades(patient, regimen)
    assert findings == []
    assert run.findings_raised == 0


def test_planted_regimen_catches_cascade(planted):
    patient, regimen = planted
    findings, _ = check_prescribing_cascades(patient, regimen)
    assert len(findings) == 1
    assert findings[0].rule_id == "prescribing-cascade:metoclopramide:levodopa-carbidopa"


def test_cascade_drug_started_before_trigger_does_not_fire():
    patient = Patient(age=70, sex="male", weight_kg=75, egfr=90, egfr_measured_at=None,
                       conditions=[], events=[], labs={})
    regimen = [
        DrugEntry(id=DrugRef("a"), substance="levodopa-carbidopa", dose=100, unit="mg",
                  frequency="three times daily", route="oral", started=date(2020, 1, 1),
                  prescriber_specialty=SpecialtyId("neurology"), indication_ref=None),
        DrugEntry(id=DrugRef("b"), substance="metoclopramide", dose=10, unit="mg",
                  frequency="three times daily", route="oral", started=date(2024, 1, 1),
                  prescriber_specialty=SpecialtyId("gastroenterology"), indication_ref=None),
    ]
    findings, _run = check_prescribing_cascades(patient, regimen)
    assert findings == []
