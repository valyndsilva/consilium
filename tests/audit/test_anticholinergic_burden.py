from datetime import date

from api.audit.anticholinergic_burden import check_anticholinergic_burden
from api.graph.state import DrugEntry, DrugRef, Patient, SpecialtyId


def test_clean_regimen_raises_nothing(clean):
    patient, regimen = clean
    findings, run = check_anticholinergic_burden(patient, regimen)
    assert findings == []
    assert run.findings_raised == 0


def test_planted_regimen_sums_to_high(planted):
    patient, regimen = planted
    findings, _ = check_anticholinergic_burden(patient, regimen)
    assert len(findings) == 1
    assert findings[0].severity == "high"
    assert "7" in findings[0].evidence


def test_below_threshold_raises_nothing():
    patient = Patient(age=70, sex="female", weight_kg=65, egfr=90, egfr_measured_at=None,
                       conditions=[], events=[], labs={})
    regimen = [
        DrugEntry(id=DrugRef("drug-1"), substance="furosemide", dose=40, unit="mg",
                  frequency="once daily", route="oral", started=date(2020, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=None),
    ]
    findings, run = check_anticholinergic_burden(patient, regimen)
    assert findings == []
    assert run.findings_raised == 0


def test_at_threshold_raises_moderate():
    patient = Patient(age=70, sex="female", weight_kg=65, egfr=90, egfr_measured_at=None,
                       conditions=[], events=[], labs={})
    regimen = [
        DrugEntry(id=DrugRef("drug-1"), substance="furosemide", dose=40, unit="mg",
                  frequency="once daily", route="oral", started=date(2020, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=None),
        DrugEntry(id=DrugRef("drug-2"), substance="digoxin", dose=125, unit="mcg",
                  frequency="once daily", route="oral", started=date(2020, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=None),
        DrugEntry(id=DrugRef("drug-3"), substance="warfarin", dose=5, unit="mg",
                  frequency="once daily", route="oral", started=date(2020, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=None),
    ]
    findings, _run = check_anticholinergic_burden(patient, regimen)
    assert len(findings) == 1
    assert findings[0].severity == "moderate"
