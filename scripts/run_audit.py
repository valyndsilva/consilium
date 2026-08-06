"""CLI: run the auditor over a sample patient and print findings.

Usage: uv run python -m scripts.run_audit [planted|clean]
"""

import sys

from api.audit.run import run_audit
from scripts.sample_patients import (
    REFERENCE_DATE,
    clean_patient,
    planted_conflicts_patient,
)


def main() -> None:
    which = sys.argv[1] if len(sys.argv) > 1 else "planted"
    patient, regimen = planted_conflicts_patient() if which == "planted" else clean_patient()

    findings, audit_log = run_audit(patient, regimen, REFERENCE_DATE)

    print(f"audited {len(regimen)} medications, {len(audit_log)} checks ran")
    for run in audit_log:
        print(f"  {run.rule_id}: {run.findings_raised} findings, {run.duration_ms:.2f}ms")

    if not findings:
        print(f"\nno findings above threshold across {len(regimen)} medications")
        return

    print(f"\n{len(findings)} findings:")
    for finding in findings:
        marker = "?" if finding.verdict == "undetermined" else finding.severity
        print(f"  [{marker}] {finding.rule_id}: {finding.human_message}")


if __name__ == "__main__":
    main()
