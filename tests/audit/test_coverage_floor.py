from datetime import date

from api.audit.coverage_floor import check_coverage_floor, compute_coverage
from api.graph.state import (
    Condition,
    ConditionRef,
    DrugEntry,
    DrugRef,
    IndicationRef,
    Patient,
    SpecialtyId,
)


def test_clean_regimen_raises_nothing(clean):
    patient, regimen = clean
    findings, _run = check_coverage_floor(patient, regimen)
    assert findings == []
    assert all(compute_coverage(patient, regimen).values())


def test_planted_regimen_catches_untreated_conditions(planted):
    patient, regimen = planted
    findings, _ = check_coverage_floor(patient, regimen)
    ids = {f.rule_id for f in findings}
    assert "coverage-floor:cond-afib" in ids
    assert "coverage-floor:cond-cognitive" in ids
    assert all(f.severity == "high" for f in findings)


def test_inactive_condition_not_required_to_be_covered():
    patient = Patient(
        age=70, sex="male", weight_kg=75, egfr=90, egfr_measured_at=None,
        conditions=[Condition(id=ConditionRef("cond-resolved"), name="past pneumonia", active=False)],
        events=[], labs={},
    )
    findings, _run = check_coverage_floor(patient, [])
    assert findings == []


def test_regimen_reduced_below_floor_is_caught():
    patient = Patient(
        age=70, sex="male", weight_kg=75, egfr=90, egfr_measured_at=None,
        conditions=[Condition(id=ConditionRef("cond-htn"), name="hypertension", active=True)],
        events=[], labs={},
    )
    covered_regimen = [
        DrugEntry(id=DrugRef("a"), substance="amlodipine", dose=5, unit="mg", frequency="once daily",
                  route="oral", started=date(2020, 1, 1), prescriber_specialty=SpecialtyId("cardiology"),
                  indication_ref=IndicationRef("cond-htn")),
    ]
    assert check_coverage_floor(patient, covered_regimen)[0] == []
    assert check_coverage_floor(patient, [])[0][0].severity == "high"
