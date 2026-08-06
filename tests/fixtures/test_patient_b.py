from api.audit.run import run_audit
from fixtures.patient_b import patient_b


def test_patient_b_matches_documented_expectation():
    patient, regimen, reference_date = patient_b()
    findings, audit_log = run_audit(patient, regimen, reference_date)

    assert len(audit_log) == 7
    assert len(findings) == 8

    by_rule = {run.rule_id: run.findings_raised for run in audit_log}
    assert by_rule == {
        "interactions": 3,
        "renal-dosing": 1,
        "anticholinergic-burden": 1,
        "stopp-start": 0,
        "duplicate-classes": 0,
        "prescribing-cascade": 1,
        "coverage-floor": 2,
    }

    undetermined = [f for f in findings if f.verdict == "undetermined"]
    assert len(undetermined) == 1
    assert undetermined[0].rule_id == "renal-dosing:digoxin"
    assert undetermined[0].missing_datum == "eGFR"

    rule_ids = {f.rule_id for f in findings}
    assert "interactions:digoxin:furosemide" in rule_ids
    assert "interactions:glipizide:citalopram" in rule_ids
    assert "interactions:donepezil:oxybutynin" in rule_ids
    assert "prescribing-cascade:oxybutynin:donepezil" in rule_ids
    assert "anticholinergic-burden" in rule_ids
    assert "coverage-floor:b-anxiety" in rule_ids
    assert "coverage-floor:b-cognitive" in rule_ids
