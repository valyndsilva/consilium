from api.audit.run import run_audit
from fixtures.patient_c import patient_c


def test_patient_c_matches_documented_expectation():
    patient, regimen, reference_date = patient_c()
    findings, audit_log = run_audit(patient, regimen, reference_date)

    assert len(audit_log) == 7
    assert len(findings) == 1

    finding = findings[0]
    assert finding.rule_id == "interactions:allopurinol:warfarin"
    assert finding.verdict == "fail"
    assert finding.severity == "low"

    assert all(run.findings_raised == 0 for run in audit_log if run.rule_id != "interactions")
