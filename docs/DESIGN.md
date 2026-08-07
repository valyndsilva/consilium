# DESIGN.md

Product and interface specification for Consilium.

---

## Design thesis

Make the disagreement visible, and make every finding traceable to a source.

Clinical software is almost uniformly ugly, and clinical AI demos are almost
uniformly a chat box. The opportunity is a tool that looks like a well-made
professional instrument: dense where data lives, quiet everywhere else, and
never decorative.

Three rules follow, overriding any other design instinct.

**No chat box as the primary interface.** Structured input, structured output.

**Every finding shows its source.** A severity badge that cannot be traced to a
published criterion is worthless here. Citation is not a footnote, it is the
product.

**Undetermined has equal visual weight to pass and fail.** Three verdict states,
three equally legible treatments. Burying uncertainty would undo the project's
central claim.

---

## Visual direction

Ground the design in the drug chart, not in healthcare marketing. Avoid the
entire genre: no soft blue gradients, no stethoscope imagery, no reassuring
stock photography. Also avoid the current generated-design defaults: cream
background with a serif display and a terracotta accent, or near-black with
one acid accent. Neither is a choice, both are habits.

Revised for phase 6+: a modern clinical dashboard rather than a flat editorial
page, closer in register to Linear or Stripe's own dashboards than to the
original hairline-only treatment. The underlying discipline is unchanged, only
its expression: still no chat box, still every finding cited, still
undetermined given equal weight. What changed is that structure is now carried
by cards with real elevation and rounded corners instead of hairline rules
alone, and severity is a legible badge, not only a left-border tint.

**Palette.** A cool near-white clinical surface, one deep near-black ink for
text, and colour reserved almost entirely for severity and specialty identity.
Three severity tints only: high, moderate, undetermined, each with a matching
soft-tint badge background so severity reads at a glance, not only from
position in a grouped list. Specialty identity gets four to six muted, clearly
distinguishable tints used consistently everywhere, so a colour always means
the same specialty. If a colour is not encoding severity or a specialty, it
should not be on the screen.

**Typography.** This carries the whole design. Two faces plus a rule.

One neutral, slightly technical sans for interface text. One monospace with
tabular figures for every dose, lab value, score and identifier. The rule: a
number that a clinician would read off a chart is always monospace, always
tabular, always right-aligned in tables so decimals stack. Real drug charts
align doses because misreading a dose is dangerous, and honouring that is a
choice grounded in the subject rather than a style preference.

Set a clear type scale with real hierarchy between a section heading, a card
title and interface text, not just a single small dense size throughout.
Findings and doses stay readable at a glance.

**Structure.** Cards with a soft shadow and rounded corners (8 to 10px) replace
hairline-only sectioning. Density where the regimen lives, generous air around
the decisions, generous internal card padding so nothing reads as cramped.

**Signature element.** The regimen diff. A before and after medication chart,
aligned in tabular monospace, with removals struck through, dose changes shown
as `10mg → 5mg` inline, and severity marks in the gutter. This is the one image
that explains the entire product without narration, and it is what goes in the
README. Everything else stays quiet so this lands.

**Motion.** Only where it carries information: advocate columns filling as agents
return, findings appearing as the auditor completes, the diff resolving between
passes. Nothing decorative. Respect reduced-motion.

---

## Screens

### 1. Patient

Pre-seeded, never blank. A visitor lands on a fully loaded fixture patient.

- Fixture selector: moderate, complex, near-clean
- Patient summary: age, sex, weight, eGFR, active conditions, recent events
- The regimen as a proper drug chart: substance, dose, frequency, route, started,
  prescriber specialty, with specialty tint in the gutter
- A visible banner stating that all patients are synthetic
- One primary action: run consultation
- A nudge inviting the visitor to remove the eGFR value and re-run, to see the
  undetermined path

### 2. Consultation

The hero screen. Three columns at full width.

Left rail: the specialty panel. One card per advocate, with its state, its drugs,
and its position once formed. Fills independently as agents return, showing a
degraded state if one times out.

Centre: the regimen, transforming. During review it carries finding marks in the
gutter as the auditor completes. After mediation it becomes the diff, with a
pass toggle so the rejected first proposal remains viewable.

Right rail: findings, grouped by severity with undetermined as its own group of
equal weight. Each finding is expandable to its evidence and source citation.
Below it, the trade-off ledger, appending as the mediator commits changes.

Header: patient reference, elapsed time, accumulated cost, run state.

Every number in a finding is clickable through to its source. The eGFR threshold,
the burden score contribution, the STOPP criterion text.

### 3. Sign-off gate

A modal halting the run.

- What is being proposed, stated plainly
- Which specialty positions it overrides, and their stated objection
- The coverage floor check, explicitly shown as passing
- Approve, reject, or annotate and continue
- A quiet line stating state is persisted and the consultation resumes on return

Not styled as a notification. It is a clinical decision point.

### 4. Trace

Post-run, one click away, never on the consultation screen.

- Graph topology, per-node latency, tokens, cost, retries
- Concurrent versus sequential timing
- Revision diff between passes
- Raw state at any checkpoint

Restraint rule: the consultation screen shows panel, regimen, findings, ledger
and nothing more. Graph internals live here. A clinical reader sees a clear
instrument, a technical reader clicks through and finds the depth.

---

## State schema

Single typed state threaded through every node, fully serialisable.

```
ConsultState
  consult_id: ConsultId, status, created_at
  patient: Patient
    age, sex, weight_kg, egfr, egfr_measured_at
    conditions: list[Condition]
    events: list[ClinicalEvent]        falls, admissions, cognitive concerns
    labs: dict[str, LabValue | None]    None is meaningful, not missing
  regimen: list[DrugEntry]
    id: DrugRef, substance, dose, unit, frequency, route, started,
    prescriber_specialty, indication_ref: IndicationRef | None
  specialties: list[SpecialtyId]        derived, drives advocate instantiation
  positions: dict[SpecialtyId, AdvocatePosition]
    defended: list[DrugRef], rationale, guideline_refs, objections
  findings: list[Finding]               only fail and undetermined, never pass
    rule_id, verdict (pass | fail | undetermined)
    severity (high | moderate | low, None unless verdict is fail)
    affected_drugs, evidence, source_citation, human_message
    missing_datum | None                populated only when undetermined
  audit_log: list[CheckRun]             every check that executed, pass included
    rule_id, scope: list[DrugRef], findings_raised, duration_ms
  proposals: list[Proposal]             every pass retained, never overwritten
    changes: list[RegimenChange]
      drug_ref: DrugRef, action (stop | reduce | substitute | monitor),
      from, to, reason
  ledger: list[TradeOff]
    change_ref: ChangeRef, overrides: list[SpecialtyId], rationale
  coverage: dict[ConditionRef, bool]    the floor, checked by audit not mediator
  revision_count
  cost_ledger                           per-node tokens and spend
  cost_ceiling                          run aborts if exceeded
  timing                                per-node, plus concurrent and sequential
  awaiting_signoff: SignoffRequest | None
```

Design notes that matter:

`verdict` and `severity` are orthogonal, not one collapsed field. `verdict` is
a check's own pass, fail or undetermined result. `severity` only has a value
when `verdict` is fail: an undetermined check evaluated nothing, so nothing was
graded, and severity is `None`. The three severity tints in the visual
direction section describe how the UI groups findings for display, not the
underlying data model.

`findings` holds only fail and undetermined results. A passing check produces
no finding, which is what makes the phase 2 acceptance criterion, a clean
regimen produces no findings, meaningful rather than vacuous. `audit_log`
holds one `CheckRun` per check that executed regardless of outcome, so the
output stays auditable: a clinician can see that all seven checks ran across
fourteen drugs and three raised findings, not just the three findings in
isolation.

`labs` maps to `LabValue | None` deliberately. An absent value is information and
must never be filled with a default.

`proposals` retains every pass. The rejected first proposal is a product feature.

`coverage` is written by the auditor, never by the mediator. The floor cannot be
enforced by the thing it constrains.

`findings` carry `source_citation` as a required field. There is no code path
that produces an uncited finding.

Reference fields (`consult_id`, `drug_ref`, `condition_ref`, `change_ref`,
`indication_ref`, `specialty`) are human-readable strings assigned
deterministically from input order (`drug-01`, `drug-02`, …), wrapped in
`NewType` aliases (`DrugRef`, `ConditionRef`, `ChangeRef`, `IndicationRef`,
`SpecialtyId`, `ConsultId`) so the type checker rejects a condition ref passed
where a drug ref belongs. Every `*_ref` field on `ConsultState` is resolved
against its target collection by a model validator, which raises on an
unresolvable reference rather than allowing it through silently.

---

## Copy rules

- Sentence case everywhere, including buttons and labels
- Findings state the criterion and what it means, never a recommendation.
  "Meets STOPP criterion D5: benzodiazepine in a patient with fall history in
  the last 3 months" not "you should stop this drug"
- Undetermined findings name the missing datum. "Cannot evaluate renal dosing:
  no eGFR recorded" not "insufficient data"
- Never address a patient. The reader is a clinician.
- No exclamation marks, no "successfully", no first person from the system
- Empty and clean states are informative, not congratulatory. "No findings above
  threshold across 6 medications" not "all clear"

---

## Accessibility floor

Not optional, and pointed given the domain. Keyboard navigable throughout,
visible focus, reduced motion respected, severity encoded by more than colour
alone, correct semantics on live-updating regions, and tabular data marked up as
real tables rather than divs.
