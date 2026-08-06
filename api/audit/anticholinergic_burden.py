"""Check 3: anticholinergic burden score, summed against a published scale.

A cumulative score of 3 or more across the regimen is the threshold the
source scale associates with cognitive impairment risk. This check operates
on the whole regimen, not drug by drug: a single Finding lists every
contributing substance.
"""

import time

from api.graph.state import CheckRun, DrugEntry, DrugRef, Finding, Patient
from data.anticholinergic_burden import ANTICHOLINERGIC_SCORES

RULE_ID = "anticholinergic-burden"

_SCORE_BY_SUBSTANCE = {s.substance_id: s for s in ANTICHOLINERGIC_SCORES}
_SIGNIFICANT_TOTAL = 3


def check_anticholinergic_burden(
    patient: Patient, regimen: list[DrugEntry]
) -> tuple[list[Finding], CheckRun]:
    started = time.perf_counter()
    findings: list[Finding] = []

    contributing = [
        (drug, _SCORE_BY_SUBSTANCE[drug.substance])
        for drug in regimen
        if drug.substance in _SCORE_BY_SUBSTANCE
    ]
    total = sum(score.score for _, score in contributing)

    if total >= _SIGNIFICANT_TOTAL:
        names = ", ".join(f"{d.substance} ({s.score})" for d, s in contributing)
        findings.append(
            Finding(
                rule_id=RULE_ID,
                verdict="fail",
                severity="high" if total >= 6 else "moderate",
                affected_drugs=[DrugRef(d.id) for d, _ in contributing],
                evidence=f"cumulative anticholinergic score {total}: {names}",
                source_citation=contributing[0][1].source_citation,
                human_message=(
                    f"cumulative anticholinergic burden score {total} across {len(contributing)} medications"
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
