# Fixture patients

Three synthetic patients, engineered for the demo, built entirely from the
30-substance palette in `data/substances.py`. No new reference data was added
for these: every finding below traces to a dataset already in `data/`.

Run any of them: `uv run python -c "from api.audit.run import run_audit; from fixtures.patient_a import patient_a; print(run_audit(*patient_a()))"`
(swap `patient_a` for `patient_b` or `patient_c`).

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
