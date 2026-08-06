from api.audit.run import run_audit


def test_clean_patient_no_findings_all_checks_ran(clean, reference_date):
    patient, regimen = clean
    findings, audit_log = run_audit(patient, regimen, reference_date)
    assert findings == []
    assert len(audit_log) == 7
    assert all(run.findings_raised == 0 for run in audit_log)


def test_planted_patient_catches_everything(planted, reference_date):
    patient, regimen = planted
    findings, audit_log = run_audit(patient, regimen, reference_date)
    assert len(audit_log) == 7
    assert len(findings) == sum(run.findings_raised for run in audit_log)
    assert len(findings) > 0
    assert all(f.verdict in {"fail", "undetermined"} for f in findings)
    assert all(f.source_citation for f in findings)
