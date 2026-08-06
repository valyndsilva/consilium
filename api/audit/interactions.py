"""Check 1: drug-drug interaction lookup, severity graded."""

import time
from itertools import combinations

from api.graph.state import CheckRun, DrugEntry, DrugRef, Finding, Patient
from data.interactions import INTERACTION_PAIRS

RULE_ID = "interactions"

_LOOKUP: dict[frozenset[str], list] = {}
for _pair in INTERACTION_PAIRS:
    _LOOKUP.setdefault(frozenset({_pair.substance_a, _pair.substance_b}), []).append(_pair)


def check_interactions(
    patient: Patient, regimen: list[DrugEntry]
) -> tuple[list[Finding], CheckRun]:
    started = time.perf_counter()
    findings: list[Finding] = []

    for drug_a, drug_b in combinations(regimen, 2):
        key = frozenset({drug_a.substance, drug_b.substance})
        for pair in _LOOKUP.get(key, []):
            findings.append(
                Finding(
                    rule_id=f"{RULE_ID}:{pair.substance_a}:{pair.substance_b}",
                    verdict="fail",
                    severity=pair.severity,
                    affected_drugs=[DrugRef(drug_a.id), DrugRef(drug_b.id)],
                    evidence=pair.mechanism,
                    source_citation=pair.source_citation,
                    human_message=(
                        f"{drug_a.substance} and {drug_b.substance} interact: {pair.mechanism}"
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
