"""Check 2: renal dose adjustment against eGFR and published thresholds.

The one check with a genuine per-patient undetermined path: a regimen drug
with a renal threshold, but no recorded eGFR, cannot be evaluated and must
say so rather than assume normal renal function.
"""

import time

from api.graph.state import CheckRun, DrugEntry, DrugRef, Finding, Patient, Severity
from data.renal_thresholds import RENAL_THRESHOLDS

RULE_ID = "renal-dosing"

_THRESHOLD_BY_SUBSTANCE = {t.substance_id: t for t in RENAL_THRESHOLDS}

_SEVERITY_BY_ACTION: dict[str, Severity] = {
    "contraindicated": "high",
    "avoid": "high",
    "reduce_dose": "moderate",
}


def check_renal_dosing(
    patient: Patient, regimen: list[DrugEntry]
) -> tuple[list[Finding], CheckRun]:
    started = time.perf_counter()
    findings: list[Finding] = []

    for drug in regimen:
        threshold = _THRESHOLD_BY_SUBSTANCE.get(drug.substance)
        if threshold is None:
            continue

        if patient.egfr is None:
            findings.append(
                Finding(
                    rule_id=f"{RULE_ID}:{drug.substance}",
                    verdict="undetermined",
                    severity=None,
                    affected_drugs=[DrugRef(drug.id)],
                    evidence=threshold.guidance,
                    source_citation=threshold.source_citation,
                    human_message=(
                        f"cannot evaluate renal dosing for {drug.substance}: eGFR not recorded"
                    ),
                    missing_datum="eGFR",
                )
            )
            continue

        if patient.egfr < threshold.egfr_threshold:
            findings.append(
                Finding(
                    rule_id=f"{RULE_ID}:{drug.substance}",
                    verdict="fail",
                    severity=_SEVERITY_BY_ACTION[threshold.action],
                    affected_drugs=[DrugRef(drug.id)],
                    evidence=threshold.guidance,
                    source_citation=threshold.source_citation,
                    human_message=(
                        f"{drug.substance} at eGFR {patient.egfr}: {threshold.guidance}"
                    ),
                )
            )

    duration_ms = (time.perf_counter() - started) * 1000
    return findings, CheckRun(
        rule_id=RULE_ID,
        scope=[DrugRef(d.id) for d in regimen],
        findings_raised=len(findings),
        duration_ms=duration_ms,
    )
