"""Check 4: STOPP/START criteria evaluated as typed predicates.

STOPP criteria that require eGFR (STOPP-H-NSAID-renal) have their own
undetermined path, same principle as the renal dosing check: the predicate
genuinely cannot be evaluated without that datum, so it must say so rather
than silently pass.

Takes an explicit reference_date rather than defaulting to today() so results
are deterministic and testable: the caller supplies the consult's created_at
date.
"""

import time
from datetime import date

from api.graph.state import CheckRun, DrugEntry, DrugRef, Finding, Patient
from data.stopp_start import STOPP_START_CRITERIA, StoppStartCriterion
from data.therapeutic_classes import THERAPEUTIC_CLASSES

RULE_ID = "stopp-start"

_CLASS_BY_SUBSTANCE = {c.substance_id: c.class_id for c in THERAPEUTIC_CLASSES}


def _matching_drugs(criterion: StoppStartCriterion, regimen: list[DrugEntry]) -> list[DrugEntry]:
    matches = []
    for drug in regimen:
        if drug.substance in criterion.trigger_substance_ids or _CLASS_BY_SUBSTANCE.get(drug.substance) in criterion.trigger_class_ids:
            matches.append(drug)
    return matches


def _has_condition(patient: Patient, name: str) -> bool:
    return any(c.active and c.name.lower() == name.lower() for c in patient.conditions)


def _has_recent_event(patient: Patient, event_type: str, within_days: int, reference: date) -> bool:
    return any(
        e.type == event_type and (reference - e.occurred_at).days <= within_days
        for e in patient.events
    )


def _stopp_finding(criterion: StoppStartCriterion, drug: DrugEntry) -> Finding:
    return Finding(
        rule_id=f"{RULE_ID}:{criterion.id}",
        verdict="fail",
        severity="moderate",
        affected_drugs=[DrugRef(drug.id)],
        evidence=criterion.criterion_text,
        source_citation=criterion.source_citation,
        human_message=f"meets {criterion.id} ({criterion.section}): {criterion.criterion_text}",
    )


def _stopp_undetermined(criterion: StoppStartCriterion, drug: DrugEntry, missing_datum: str) -> Finding:
    return Finding(
        rule_id=f"{RULE_ID}:{criterion.id}",
        verdict="undetermined",
        severity=None,
        affected_drugs=[DrugRef(drug.id)],
        evidence=criterion.criterion_text,
        source_citation=criterion.source_citation,
        human_message=f"cannot evaluate {criterion.id} for {drug.substance}: {missing_datum} not recorded",
        missing_datum=missing_datum,
    )


def check_stopp_start(
    patient: Patient, regimen: list[DrugEntry], reference_date: date
) -> tuple[list[Finding], CheckRun]:
    started = time.perf_counter()
    findings: list[Finding] = []

    for criterion in STOPP_START_CRITERIA:
        if criterion.kind == "start":
            if criterion.requires_condition_present and _has_condition(
                patient, criterion.requires_condition_present
            ):
                has_class = any(
                    _CLASS_BY_SUBSTANCE.get(d.substance) == criterion.missing_class_id
                    for d in regimen
                )
                if not has_class:
                    findings.append(
                        Finding(
                            rule_id=f"{RULE_ID}:{criterion.id}",
                            verdict="fail",
                            severity="moderate",
                            affected_drugs=[],
                            evidence=criterion.criterion_text,
                            source_citation=criterion.source_citation,
                            human_message=f"meets {criterion.id} ({criterion.section}): {criterion.criterion_text}",
                        )
                    )
            continue

        for drug in _matching_drugs(criterion, regimen):
            if criterion.requires_egfr_below is not None:
                if patient.egfr is None:
                    findings.append(_stopp_undetermined(criterion, drug, "eGFR"))
                elif patient.egfr < criterion.requires_egfr_below:
                    findings.append(_stopp_finding(criterion, drug))
                continue

            if criterion.requires_event_type is not None:
                if _has_recent_event(
                    patient, criterion.requires_event_type,
                    criterion.requires_event_within_days or 0, reference_date,
                ):
                    findings.append(_stopp_finding(criterion, drug))
                continue

            if criterion.requires_duration_days_exceeds is not None:
                duration_ok = (reference_date - drug.started).days > criterion.requires_duration_days_exceeds
                indication_ok = not criterion.requires_no_indication or drug.indication_ref is None
                if duration_ok and indication_ok:
                    findings.append(_stopp_finding(criterion, drug))
                continue

            if criterion.requires_condition_absent is not None:
                if not _has_condition(patient, criterion.requires_condition_absent):
                    findings.append(_stopp_finding(criterion, drug))
                continue

    duration_ms = (time.perf_counter() - started) * 1000
    return findings, CheckRun(
        rule_id=RULE_ID,
        scope=[DrugRef(d.id) for d in regimen],
        findings_raised=len(findings),
        duration_ms=duration_ms,
    )
