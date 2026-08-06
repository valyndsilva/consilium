from api.audit.run import run_audit
from fixtures.patient_a import patient_a


def test_patient_a_matches_documented_expectation():
    patient, regimen, reference_date = patient_a()
    findings, audit_log = run_audit(patient, regimen, reference_date)

    assert len(audit_log) == 7
    assert len(findings) == 4

    rule_ids = {f.rule_id for f in findings}
    assert rule_ids == {
        "interactions:furosemide:ibuprofen",
        "stopp-start:STOPP-D5",
        "stopp-start:STOPP-B-loop-diuretic",
        "duplicate-classes:ssri",
    }
    assert all(f.verdict == "fail" for f in findings)
    assert all(f.severity == "moderate" for f in findings)
    assert all(f.source_citation for f in findings)
