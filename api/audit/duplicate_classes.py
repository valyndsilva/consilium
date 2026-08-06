"""Check 5: duplicate therapeutic class detection."""

import time
from collections import defaultdict

from api.graph.state import CheckRun, DrugEntry, DrugRef, Finding, Patient
from data.therapeutic_classes import THERAPEUTIC_CLASSES

RULE_ID = "duplicate-classes"

_CLASS_BY_SUBSTANCE = {c.substance_id: c for c in THERAPEUTIC_CLASSES}


def check_duplicate_classes(
    patient: Patient, regimen: list[DrugEntry]
) -> tuple[list[Finding], CheckRun]:
    started = time.perf_counter()
    findings: list[Finding] = []

    by_class: dict[str, list[DrugEntry]] = defaultdict(list)
    for drug in regimen:
        klass = _CLASS_BY_SUBSTANCE.get(drug.substance)
        if klass is not None:
            by_class[klass.class_id].append(drug)

    for class_id, drugs in by_class.items():
        if len(drugs) < 2:
            continue
        klass = _CLASS_BY_SUBSTANCE[drugs[0].substance]
        names = ", ".join(d.substance for d in drugs)
        findings.append(
            Finding(
                rule_id=f"{RULE_ID}:{class_id}",
                verdict="fail",
                severity="moderate",
                affected_drugs=[DrugRef(d.id) for d in drugs],
                evidence=f"{len(drugs)} medications in the {klass.class_name} class: {names}",
                source_citation=klass.source_citation,
                human_message=f"duplicate {klass.class_name}: {names}",
            )
        )

    duration_ms = (time.perf_counter() - started) * 1000
    return findings, CheckRun(
        rule_id=RULE_ID,
        scope=[DrugRef(d.id) for d in regimen],
        findings_raised=len(findings),
        duration_ms=duration_ms,
    )
