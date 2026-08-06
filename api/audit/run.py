"""Runs all seven checks and assembles findings and the audit log.

Zero LLM calls anywhere in this module or anything it imports. This is the
one function the review node (and the CLI) call to audit a regimen.
"""

from datetime import date

from api.audit.anticholinergic_burden import check_anticholinergic_burden
from api.audit.coverage_floor import check_coverage_floor
from api.audit.duplicate_classes import check_duplicate_classes
from api.audit.interactions import check_interactions
from api.audit.prescribing_cascades import check_prescribing_cascades
from api.audit.renal_dosing import check_renal_dosing
from api.audit.stopp_start import check_stopp_start
from api.graph.state import CheckRun, DrugEntry, Finding, Patient


def run_audit(
    patient: Patient, regimen: list[DrugEntry], reference_date: date
) -> tuple[list[Finding], list[CheckRun]]:
    findings: list[Finding] = []
    audit_log: list[CheckRun] = []

    for check_findings, check_run in [
        check_interactions(patient, regimen),
        check_renal_dosing(patient, regimen),
        check_anticholinergic_burden(patient, regimen),
        check_stopp_start(patient, regimen, reference_date),
        check_duplicate_classes(patient, regimen),
        check_prescribing_cascades(patient, regimen),
        check_coverage_floor(patient, regimen),
    ]:
        findings.extend(check_findings)
        audit_log.append(check_run)

    return findings, audit_log
