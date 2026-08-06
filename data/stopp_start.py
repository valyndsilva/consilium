"""STOPP/START criteria transcribed as typed predicates.

STOPP flags a drug that should be stopped or reconsidered. START flags a drug
class that is absent despite a documented indication for it. Fields describe
the trigger structurally; phase 2's auditor evaluates them against a patient
and regimen. Criterion wording is quoted or closely paraphrased from the
source; criterion numbering follows the source's section lettering, not
necessarily the exact sub-item number, which should be re-verified against
the paper before any production use. See data/README.md.

Source: O'Mahony D, O'Sullivan D, Byrne S, O'Connor MN, Ryan C, Gallagher P.
"STOPP/START criteria for potentially inappropriate prescribing in older
people: version 2." Age and Ageing. 2015;44(2):213-218.
"""

from pydantic import BaseModel


class StoppStartCriterion(BaseModel):
    id: str
    kind: str  # stopp | start
    section: str
    criterion_text: str
    source_citation: str

    trigger_substance_ids: list[str] = []
    trigger_class_ids: list[str] = []
    requires_event_type: str | None = None
    requires_event_within_days: int | None = None
    requires_egfr_below: float | None = None
    requires_duration_days_exceeds: int | None = None
    requires_no_indication: bool = False
    requires_condition_absent: str | None = None

    # START only
    requires_condition_present: str | None = None
    missing_class_id: str | None = None


_STOPP_START_V2 = "O'Mahony et al., STOPP/START criteria v2, Age and Ageing 2015;44(2):213-218"

STOPP_START_CRITERIA: list[StoppStartCriterion] = [
    StoppStartCriterion(
        id="STOPP-D5", kind="stopp", section="D — central nervous system and psychotropic drugs",
        criterion_text="Benzodiazepines in patients prone to falls: risk of sedation, impaired balance.",
        source_citation=_STOPP_START_V2,
        trigger_class_ids=["benzodiazepine"],
        requires_event_type="fall", requires_event_within_days=90,
    ),
    StoppStartCriterion(
        id="STOPP-D-TCA", kind="stopp", section="D — central nervous system and psychotropic drugs",
        criterion_text="Tricyclic antidepressants in patients with a history of falls: sedative and hypotensive effects.",
        source_citation=_STOPP_START_V2,
        trigger_substance_ids=["amitriptyline"],
        requires_event_type="fall", requires_event_within_days=90,
    ),
    StoppStartCriterion(
        id="STOPP-D-antipsychotic", kind="stopp", section="D — central nervous system and psychotropic drugs",
        criterion_text="Antipsychotics in patients with a history of falls: gait and extrapyramidal effects increase fall risk.",
        source_citation=_STOPP_START_V2,
        trigger_class_ids=["atypical-antipsychotic"],
        requires_event_type="fall", requires_event_within_days=90,
    ),
    StoppStartCriterion(
        id="STOPP-F-PPI", kind="stopp", section="F — gastrointestinal system",
        criterion_text="Proton pump inhibitor at full therapeutic dose for over 8 weeks without a documented indication.",
        source_citation=_STOPP_START_V2,
        trigger_class_ids=["proton-pump-inhibitor"],
        requires_duration_days_exceeds=56, requires_no_indication=True,
    ),
    StoppStartCriterion(
        id="STOPP-H-NSAID-renal", kind="stopp", section="H — musculoskeletal system",
        criterion_text="NSAID with chronic kidney disease: risk of deteriorating renal function.",
        source_citation=_STOPP_START_V2,
        trigger_class_ids=["nsaid"],
        requires_egfr_below=50,
    ),
    StoppStartCriterion(
        id="STOPP-B-loop-diuretic", kind="stopp", section="B — cardiovascular system",
        criterion_text="Loop diuretic for dependent ankle oedema without a diagnosis of heart failure.",
        source_citation=_STOPP_START_V2,
        trigger_class_ids=["loop-diuretic"],
        requires_condition_absent="heart failure",
    ),
    StoppStartCriterion(
        id="START-A1", kind="start", section="A — cardiovascular system",
        criterion_text="Vitamin K antagonist or equivalent anticoagulant in the presence of chronic atrial fibrillation.",
        source_citation=_STOPP_START_V2,
        requires_condition_present="atrial fibrillation",
        missing_class_id="vitamin-k-antagonist",
    ),
]
