"""Check 7: coverage floor. Every active condition must still have treatment.

The safety gate, not a preference: CLAUDE.md is explicit that a regimen
failing this is rejected outright, never presented as a trade-off. This check
takes whatever regimen it is handed, the original today, a mediator's
proposal from phase 5 onward, so the same function verifies both.
"""

import time

from api.graph.state import CheckRun, ConditionRef, DrugEntry, Finding, Patient

RULE_ID = "coverage-floor"


def compute_coverage(patient: Patient, regimen: list[DrugEntry]) -> dict[ConditionRef, bool]:
    treated_conditions = {d.indication_ref for d in regimen if d.indication_ref is not None}
    return {
        c.id: c.id in treated_conditions
        for c in patient.conditions
        if c.active
    }


def check_coverage_floor(
    patient: Patient, regimen: list[DrugEntry]
) -> tuple[list[Finding], CheckRun]:
    started = time.perf_counter()
    findings: list[Finding] = []

    coverage = compute_coverage(patient, regimen)
    conditions_by_id = {c.id: c for c in patient.conditions}

    for condition_id, covered in coverage.items():
        if not covered:
            condition = conditions_by_id[condition_id]
            findings.append(
                Finding(
                    rule_id=f"{RULE_ID}:{condition_id}",
                    verdict="fail",
                    severity="high",
                    affected_drugs=[],
                    evidence=f"no medication in the regimen treats {condition.name}",
                    source_citation="coverage floor: every active condition must remain treated after reduction",
                    human_message=f"{condition.name} would be left untreated",
                )
            )

    duration_ms = (time.perf_counter() - started) * 1000
    return findings, CheckRun(
        rule_id=RULE_ID,
        scope=[d.id for d in regimen],
        findings_raised=len(findings),
        duration_ms=duration_ms,
    )
