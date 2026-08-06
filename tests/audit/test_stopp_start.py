from datetime import date

from api.audit.stopp_start import check_stopp_start
from api.graph.state import DrugEntry, DrugRef, Patient, SpecialtyId


def test_clean_regimen_raises_nothing(clean, reference_date):
    patient, regimen = clean
    findings, run = check_stopp_start(patient, regimen, reference_date)
    assert findings == []
    assert run.findings_raised == 0


def test_planted_regimen_catches_all_criteria(planted, reference_date):
    patient, regimen = planted
    findings, _ = check_stopp_start(patient, regimen, reference_date)
    ids = {f.rule_id for f in findings}
    assert ids == {
        "stopp-start:STOPP-D5",
        "stopp-start:STOPP-D-TCA",
        "stopp-start:STOPP-F-PPI",
        "stopp-start:STOPP-H-NSAID-renal",
        "stopp-start:STOPP-B-loop-diuretic",
        "stopp-start:START-A1",
    }
    assert all(f.verdict == "fail" for f in findings)


def test_undetermined_when_egfr_missing_for_nsaid_criterion(reference_date):
    patient = Patient(age=80, sex="female", weight_kg=60, egfr=None, egfr_measured_at=None,
                       conditions=[], events=[], labs={})
    regimen = [
        DrugEntry(id=DrugRef("a"), substance="ibuprofen", dose=400, unit="mg",
                  frequency="three times daily", route="oral", started=date(2024, 1, 1),
                  prescriber_specialty=SpecialtyId("rheumatology"), indication_ref=None),
    ]
    findings, _run = check_stopp_start(patient, regimen, reference_date)
    assert len(findings) == 1
    assert findings[0].verdict == "undetermined"
    assert findings[0].missing_datum == "eGFR"


def test_start_criterion_not_raised_when_class_present(reference_date):
    from api.graph.state import Condition, ConditionRef, IndicationRef

    patient = Patient(
        age=80, sex="female", weight_kg=60, egfr=90, egfr_measured_at=None,
        conditions=[Condition(id=ConditionRef("cond-afib"), name="atrial fibrillation", active=True)],
        events=[], labs={},
    )
    regimen = [
        DrugEntry(id=DrugRef("a"), substance="warfarin", dose=5, unit="mg",
                  frequency="once daily", route="oral", started=date(2020, 1, 1),
                  prescriber_specialty=SpecialtyId("cardiology"), indication_ref=IndicationRef("cond-afib")),
    ]
    findings, _run = check_stopp_start(patient, regimen, reference_date)
    assert not any(f.rule_id == "stopp-start:START-A1" for f in findings)
