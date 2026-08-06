"""Check 6: prescribing cascade matching against published cascade pairs.

A cascade only fires if the cascade drug was started on or after the trigger
drug: two drugs merely co-occurring is not evidence one caused the other to
be prescribed.
"""

import time

from api.graph.state import CheckRun, DrugEntry, DrugRef, Finding, Patient
from data.cascade_pairs import CASCADE_PAIRS

RULE_ID = "prescribing-cascade"


def check_prescribing_cascades(
    patient: Patient, regimen: list[DrugEntry]
) -> tuple[list[Finding], CheckRun]:
    started = time.perf_counter()
    findings: list[Finding] = []

    by_substance = {d.substance: d for d in regimen}

    for cascade in CASCADE_PAIRS:
        trigger = by_substance.get(cascade.trigger_substance_id)
        cascaded = by_substance.get(cascade.cascade_substance_id)
        if trigger is None or cascaded is None:
            continue
        if cascaded.started < trigger.started:
            continue

        findings.append(
            Finding(
                rule_id=f"{RULE_ID}:{cascade.trigger_substance_id}:{cascade.cascade_substance_id}",
                verdict="fail",
                severity="moderate",
                affected_drugs=[DrugRef(trigger.id), DrugRef(cascaded.id)],
                evidence=cascade.mechanism,
                source_citation=cascade.source_citation,
                human_message=(
                    f"{cascaded.substance} started {cascaded.started} may be treating a side "
                    f"effect of {trigger.substance} (started {trigger.started}): {cascade.mechanism}"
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
