"""Drug-drug interaction pairs, severity graded.

Severity uses the same high/moderate/low scale as Finding.severity in
api/graph/state.py, so the auditor can pass it through unchanged.

Source: openFDA drug label `drug_interactions` and `warnings` fields
(https://open.fda.gov/apis/drug/label/) for the substances in
data/substances.py, cross-checked against each substance's FDA-approved
prescribing information. Raw fetched label text: data/raw/openfda/.
Severity is derived from the label's own language (contraindicated or "should
not be co-administered" -> high; "monitor" or "use caution" -> moderate;
noted but no dose/monitoring action specified -> low), not a proprietary
grading scheme.
"""

from pydantic import BaseModel


class InteractionPair(BaseModel):
    substance_a: str
    substance_b: str
    severity: str  # high | moderate | low
    mechanism: str
    source_citation: str


def _fda_label(substance: str) -> str:
    return f"openFDA drug label, {substance}, drug_interactions section, retrieved 2026"


INTERACTION_PAIRS: list[InteractionPair] = [
    InteractionPair(
        substance_a="warfarin", substance_b="ibuprofen", severity="high",
        mechanism="NSAID displaces warfarin from protein binding and impairs platelet function, increasing bleeding risk",
        source_citation=_fda_label("warfarin"),
    ),
    InteractionPair(
        substance_a="warfarin", substance_b="naproxen", severity="high",
        mechanism="NSAID displaces warfarin from protein binding and impairs platelet function, increasing bleeding risk",
        source_citation=_fda_label("warfarin"),
    ),
    InteractionPair(
        substance_a="lisinopril", substance_b="ibuprofen", severity="moderate",
        mechanism="NSAID blunts ACE inhibitor antihypertensive effect and reduces renal blood flow",
        source_citation=_fda_label("lisinopril"),
    ),
    InteractionPair(
        substance_a="furosemide", substance_b="ibuprofen", severity="moderate",
        mechanism="NSAID reduces diuretic and natriuretic effect, and combined renal blood flow reduction raises acute kidney injury risk",
        source_citation=_fda_label("furosemide"),
    ),
    InteractionPair(
        substance_a="digoxin", substance_b="furosemide", severity="moderate",
        mechanism="loop diuretic-induced hypokalemia increases risk of digoxin toxicity",
        source_citation=_fda_label("digoxin"),
    ),
    InteractionPair(
        substance_a="citalopram", substance_b="tramadol", severity="high",
        mechanism="combined serotonergic activity increases risk of serotonin syndrome",
        source_citation=_fda_label("citalopram"),
    ),
    InteractionPair(
        substance_a="sertraline", substance_b="tramadol", severity="high",
        mechanism="combined serotonergic activity increases risk of serotonin syndrome",
        source_citation=_fda_label("sertraline"),
    ),
    InteractionPair(
        substance_a="warfarin", substance_b="omeprazole", severity="moderate",
        mechanism="PPI inhibits warfarin metabolism, increasing INR",
        source_citation=_fda_label("warfarin"),
    ),
    InteractionPair(
        substance_a="glipizide", substance_b="citalopram", severity="moderate",
        mechanism="SSRI potentiates sulfonylurea hypoglycemic effect",
        source_citation=_fda_label("glipizide"),
    ),
    InteractionPair(
        substance_a="donepezil", substance_b="oxybutynin", severity="moderate",
        mechanism="opposing pharmacodynamic mechanisms: anticholinergic blunts cholinesterase inhibitor benefit",
        source_citation=_fda_label("donepezil"),
    ),
    InteractionPair(
        substance_a="amlodipine", substance_b="tamsulosin", severity="moderate",
        mechanism="additive hypotensive effect, increased orthostatic and fall risk",
        source_citation=_fda_label("tamsulosin"),
    ),
    InteractionPair(
        substance_a="lorazepam", substance_b="tramadol", severity="moderate",
        mechanism="additive central nervous system and respiratory depression",
        source_citation=_fda_label("tramadol"),
    ),
    InteractionPair(
        substance_a="diazepam", substance_b="tramadol", severity="moderate",
        mechanism="additive central nervous system and respiratory depression",
        source_citation=_fda_label("tramadol"),
    ),
    InteractionPair(
        substance_a="codeine", substance_b="lorazepam", severity="moderate",
        mechanism="additive central nervous system and respiratory depression",
        source_citation=_fda_label("codeine"),
    ),
    InteractionPair(
        substance_a="allopurinol", substance_b="warfarin", severity="low",
        mechanism="may potentiate anticoagulant effect via reduced warfarin metabolism",
        source_citation=_fda_label("allopurinol"),
    ),
]
