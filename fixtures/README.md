# Fixture patients

Ten synthetic patients, built entirely from the 30-substance palette in
`data/substances.py`. No new reference data was added for these: every
finding below traces to a dataset already in `data/`. Patients A, B and C were
built in phase 3 for the demo UI; D through J were added in phase 6
specifically to exercise auditor paths A/B/C don't reach — a real
renal-dosing fail (not just undetermined), START, duplicate benzodiazepines,
the antipsychotic and PPI STOPP criteria, all three cascade pairs not already
covered, and a larger zero-finding clean case.

Run any of them: `uv run python -c "from api.audit.run import run_audit; from fixtures.patient_a import patient_a; print(run_audit(*patient_a()))"`
(swap `patient_a` for any of `patient_b` through `patient_j`).

---

## Patient A — moderate

9 drugs, 3 specialties (cardiology, psychiatry, rheumatology), 79-year-old
female, eGFR 70, one fall 22 days before the reference date.

**4 findings, planted deliberately:**

1. **Interaction, moderate** — furosemide + ibuprofen. The NSAID blunts the
   diuretic's effect and both reduce renal blood flow.
2. **STOPP-D5, moderate** — diazepam in a patient with a fall in the last 90
   days.
3. **STOPP-B, moderate** — furosemide with no heart failure diagnosis on
   file. Its indication is deliberately left undocumented: this is the
   classic "started for ankle swelling, never reviewed" pattern the
   criterion targets.
4. **Duplicate class, moderate** — citalopram and sertraline, both SSRIs,
   both nominally treating the same depression diagnosis.

**Deliberately avoided, worth knowing about:** lisinopril also interacts with
ibuprofen in `data/interactions.py`, so lisinopril was left out of the
regimen entirely rather than risk a 5th finding. Amlodipine and furosemide
each sit on one end of a cascade pair with each other and with ibuprofen
(`data/cascade_pairs.py`); their start dates are ordered furosemide (2010) <
amlodipine (2015) < ibuprofen (2026) specifically so neither cascade's
"cascade drug started after trigger" condition is met. Every other active
condition (hypertension, hyperlipidemia, anxiety, osteoarthritis, gout,
polymyalgia rheumatica) is fully covered by a drug's `indication_ref`, so the
coverage floor stays clean.

---

## Patient B — complex

14 drugs, 5 specialties (cardiology, endocrinology, psychiatry, neurology,
urology), 87-year-old male, **eGFR not recorded**.

**8 findings.** PLAN.md asks for "cascade plus interaction plus renal issue,
one finding undeterminable without a missing lab value" — that's the floor,
not the ceiling; a 14-drug regimen genuinely produces more than three
findings, and every one of the 8 is accounted for below.

1–3. **Interactions, moderate** — digoxin + furosemide (hypokalemia
   potentiates digoxin toxicity), glipizide + citalopram (SSRI potentiates
   hypoglycemia), donepezil + oxybutynin (opposing mechanisms).
4. **Renal, undetermined** — digoxin has a renal threshold in
   `data/renal_thresholds.py`, but this patient's eGFR is absent, not
   assumed normal. This is the one undeterminable finding PLAN.md calls for.
5. **Anticholinergic burden, high** — cumulative score 9 (amitriptyline 3,
   oxybutynin 3, warfarin 1, digoxin 1, furosemide 1).
6. **Cascade, moderate** — oxybutynin (started 2023) preceding donepezil
   (started 2025). Note this is the *same drug pair* as finding 3: a real
   anticholinergic-versus-cholinesterase-inhibitor conflict is legitimately
   both an interaction and a cascade, caught from two angles by two
   different checks. Not a bug.
7–8. **Coverage, high** — lorazepam (for anxiety) and donepezil (for
   cognitive impairment) are both present with `indication_ref=None`: two
   drugs whose conditions are on the patient's problem list but never
   formally linked to the prescription. Coverage floor correctly reads that
   as those conditions being untreated, since nothing points at them.

**Deliberately avoided:** metformin, gabapentin, memantine, allopurinol,
tramadol and codeine (the other renal-threshold substances) are all absent,
specifically so the renal check produces exactly one undetermined finding,
not five. Atrial fibrillation and heart failure are both present *and*
correctly covered (warfarin, digoxin/furosemide respectively), demonstrating
the auditor doesn't flag correctly-treated conditions.

---

## Patient C — near-clean

6 drugs, 71-year-old male, eGFR 65, no events.

**1 finding:** allopurinol + warfarin, **low** severity — a real interaction
(reduced warfarin metabolism), but the only `low`-severity entry in the
entire interaction dataset. This is deliberate: every other check in this
codebase assigns fixed severities (STOPP, duplicates and cascades are always
moderate; renal and coverage are always high), so a "minor" finding can only
come from this one interaction pair. That scarcity is itself worth knowing
before treating "low severity" as a normal, frequent output.

Every condition (gout, atrial fibrillation, hypothyroidism, hypertension,
hyperlipidemia, benign prostatic hyperplasia) is covered 1:1 by a drug, all
six drugs sit in distinct therapeutic classes, and eGFR 65 sits safely above
every threshold that could fire. This patient exists to prove the auditor
doesn't over-flag a genuinely ordinary regimen — a system that flags
everything is as useless as one that flags nothing.

---

## Patient D — renal impairment

2 drugs, 2 specialties (cardiology, neurology), 84-year-old male, **eGFR 25**.

**3 findings:**

1. **Renal, moderate** — digoxin at eGFR 25, below its threshold of 60.
2. **Renal, moderate** — gabapentin at eGFR 25, below its threshold of 60.
3. **START-A1, moderate** — atrial fibrillation is on the problem list with no
   vitamin K antagonist (or equivalent) anywhere in the regimen.

The other two fixtures with a renal-threshold substance (B, J) either lack a
recorded eGFR or sit above every threshold; this is the only fixture where the
renal check actually fails rather than passing or going undetermined.

---

## Patient E — duplicate sedatives after a fall

4 drugs, 2 specialties (psychiatry, cardiology), 81-year-old female, one fall
17 days before the reference date.

**5 findings:**

1. **STOPP-D5, moderate** — diazepam, benzodiazepine class, recent fall.
2. **STOPP-D5, moderate** — lorazepam, same criterion, same fall: the check
   fires once per matching drug, not once per criterion, so a patient on two
   benzodiazepines after a fall gets two separate findings.
3. **STOPP-D-TCA, moderate** — amitriptyline, recent fall.
4. **Duplicate class, moderate** — diazepam and lorazepam, both
   benzodiazepines.
5. **Anticholinergic burden, moderate** — amitriptyline alone scores exactly
   3, the significance threshold. Deliberately placed at the boundary rather
   than well above it, to prove the check fires at `>=` and not only when the
   total is unambiguously high the way patient B's score of 9 is.

---

## Patient F — antipsychotic and an undocumented long-term PPI

2 drugs, 2 specialties (psychiatry, gastroenterology), 88-year-old male, one
fall 19 days before the reference date.

**2 findings:**

1. **STOPP-D-antipsychotic, moderate** — quetiapine, recent fall.
2. **STOPP-F-PPI, moderate** — omeprazole, started 2015, `indication_ref` left
   `None`: over 8 weeks at full dose with no documented reason on file.

---

## Patient G — NSAID in reduced kidney function

2 drugs, 2 specialties (rheumatology, cardiology), 76-year-old female, **eGFR
45**.

**2 findings:**

1. **STOPP-H-NSAID-renal, moderate** — ibuprofen with eGFR below 50.
2. **Cascade, moderate** — amlodipine (started 2021) added after ibuprofen
   (started 2020): NSAID-induced fluid retention read as new hypertension.

---

## Patient H — antiemetic-induced parkinsonism

2 drugs, 2 specialties (gastroenterology, neurology), 79-year-old male, eGFR
68.

**1 finding:**

1. **Cascade, moderate** — levodopa-carbidopa (started 2022) added after
   metoclopramide (started 2019): drug-induced parkinsonism treated as
   Parkinson's disease rather than reconsidering the antiemetic. The only
   finding this fixture produces, by design, so the cascade check can be
   verified in isolation from every other check.

---

## Patient I — calcium channel blocker oedema treated with a diuretic

2 drugs, 1 specialty (cardiology), 82-year-old female, eGFR 72.

**2 findings:**

1. **STOPP-B, moderate** — furosemide, `indication_ref` left `None`, no heart
   failure diagnosis on file.
2. **Cascade, moderate** — furosemide (started 2022) added after amlodipine
   (started 2018): the same "ankle swelling, never reviewed" pattern as
   patient A's STOPP-B finding, but here it's also caught as a cascade,
   because the trigger and cascade drug are the calcium channel
   blocker/diuretic pair in `data/cascade_pairs.py`. Two checks, two angles,
   same underlying prescribing error — not a bug, same as patient B's
   interaction/cascade overlap.

---

## Patient J — clean, at scale

4 drugs, 2 specialties (cardiology, endocrinology), 68-year-old male, eGFR 85,
no events.

**0 findings.** Patient C already proves the auditor doesn't over-flag a
near-clean regimen; this fixture proves the same thing with zero findings
rather than one, and with four drugs across two specialties rather than six
across three, specifically as a regression fixture the eval harness can
assert produces an exactly empty findings list. Every condition (hypertension,
hyperlipidemia, hypothyroidism, type 2 diabetes) is covered 1:1, all four
substances sit in distinct therapeutic classes with no interaction or cascade
pairing between any of them, none carry an anticholinergic score, and eGFR 85
clears every renal threshold in the dataset.
