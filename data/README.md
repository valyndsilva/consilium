# Clinical reference data

Everything in this directory is loadable, typed and cited. Nothing here is
fetched at runtime: `scripts/fetch_reference.py` fetches raw source material
once into `data/raw/`, and the typed datasets below are transcribed from that
and from published literature, each entry citing exactly where it came from.

## What's here

| File | What it holds | Source |
| --- | --- | --- |
| `substances.py` | fixed 30-drug palette, six specialties | curated for this project |
| `therapeutic_classes.py` | pharmacologic class per substance | RxClass (NLM) |
| `interactions.py` | 15 drug-drug pairs, severity graded | openFDA drug label text |
| `renal_thresholds.py` | eGFR-banded dose actions, 7 substances | FDA prescribing information |
| `anticholinergic_burden.py` | ACB scores, 6 substances | Boustani et al. 2008 |
| `stopp_start.py` | 6 STOPP + 1 START criteria | O'Mahony et al., STOPP/START v2, 2015 |
| `cascade_pairs.py` | 4 prescribing cascade pairs | Rochon & Gurwitz 1997, and per-entry |

## Coverage limits

This is a demonstration dataset built to exercise the seven deterministic
checks against a bounded, deliberately chosen set of substances. It is not a
clinically validated formulary and should not inform real prescribing
decisions. Specifically:

**The 30-substance palette is not exhaustive.** It was chosen to give the
auditor real material to work with: renal-critical drugs, high anticholinergic
burden drugs, classic interacting pairs, and classic cascade pairs, across six
specialties. A real deployment would need a formulary-wide dataset.

**Interaction severity is derived from label language, not a graded
database.** openFDA's `drug_interactions` field is free text describing
clinical significance, not a machine-readable severity code. Severity here
was assigned by reading that text against the label's own words
(contraindicated language -> high, monitor/caution language -> moderate).
Only 15 pairs are covered, chosen from within the palette, not a full
pairwise interaction check.

**Renal thresholds capture one decisive cutoff per substance, not a full
dosing table.** Several of these drugs (gabapentin, allopurinol) have
multi-band dose reduction schedules in their labels; only the point at which
the auditor should flag for review is captured, not the full adjustment
curve. Only substances in the palette with well-documented renal dosing
guidance are covered: 7 of 30.

**Anticholinergic burden scores cover 6 of 30 substances.** The Boustani ACB
scale predates several drugs in this palette, most notably quetiapine, which
has recognised anticholinergic activity but no score in the source scale as
transcribed here. A cumulative ACB check against this data will undercount
burden for regimens that include unscored substances.

**STOPP/START coverage is illustrative, not comprehensive.** The published
criteria set runs to over 80 STOPP and 30 START items; 7 are transcribed here,
chosen to be triggerable by the substances in the palette. Criterion section
letters are accurate; sub-item numbers should be re-verified against the
source paper before any use beyond this project.

**Cascade pairs are 4 well-documented examples, not a systematic review.**
Real prescribing cascades are numerous and often specific to a drug class
rather than a substance pair; this file demonstrates the detection mechanism
rather than attempting completeness.

**Duplicate therapeutic class detection depends entirely on
`therapeutic_classes.py`'s taxonomy being complete for the palette**, which it
is: all 30 substances have exactly one class assigned. A substance outside the
palette has no class and cannot be checked for duplication.
