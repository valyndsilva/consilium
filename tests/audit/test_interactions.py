from datetime import date

from api.audit.interactions import check_interactions
from api.graph.state import DrugEntry, DrugRef, Patient, SpecialtyId


def test_clean_regimen_raises_nothing(clean):
    patient, regimen = clean
    findings, run = check_interactions(patient, regimen)
    assert findings == []
    assert run.findings_raised == 0
    assert run.scope == [d.id for d in regimen]


def test_planted_regimen_catches_known_pairs(planted):
    patient, regimen = planted
    findings, _ = check_interactions(patient, regimen)
    pairs = {frozenset(f.affected_drugs) for f in findings}
    assert frozenset({DrugRef("drug-citalopram"), DrugRef("drug-tramadol")}) in pairs
    assert all(f.verdict == "fail" for f in findings)
    assert all(f.severity in {"high", "moderate", "low"} for f in findings)


def test_no_interaction_for_unlisted_pair():
    patient = Patient(age=70, sex="male", weight_kg=75, egfr=90, egfr_measured_at=None,
                       conditions=[], events=[], labs={})
    regimen = [
        DrugEntry(id=DrugRef("a"), substance="levothyroxine", dose=50, unit="mcg", frequency="once daily",
                  route="oral", started=date(2020, 1, 1), prescriber_specialty=SpecialtyId("endocrinology"),
                  indication_ref=None),
        DrugEntry(id=DrugRef("b"), substance="allopurinol", dose=100, unit="mg", frequency="once daily",
                  route="oral", started=date(2020, 1, 1), prescriber_specialty=SpecialtyId("rheumatology"),
                  indication_ref=None),
    ]
    findings, run = check_interactions(patient, regimen)
    assert findings == []
    assert run.findings_raised == 0


def test_empty_regimen():
    patient = Patient(age=70, sex="male", weight_kg=75, egfr=90, egfr_measured_at=None,
                       conditions=[], events=[], labs={})
    findings, run = check_interactions(patient, [])
    assert findings == []
    assert run.scope == []
