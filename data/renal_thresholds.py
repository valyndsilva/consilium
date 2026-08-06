"""Renal dose adjustment thresholds by substance.

Each entry names the eGFR value below which the auditor should flag the
substance, and the action the prescribing information calls for at that
level. Where the label describes a range of adjustments, only the clinically
decisive threshold is captured here: this is a demonstration dataset, not a
full renal dosing reference. See data/README.md for coverage limits.

Source: FDA-approved prescribing information, renal impairment dosing
section, per substance. Raw fetched label text: data/raw/openfda/.
"""

from pydantic import BaseModel


class RenalThreshold(BaseModel):
    substance_id: str
    egfr_threshold: float
    action: str  # contraindicated | avoid | reduce_dose
    guidance: str
    source_citation: str


def _label(substance: str) -> str:
    return f"FDA prescribing information, {substance}, renal impairment dosing, retrieved 2026"


RENAL_THRESHOLDS: list[RenalThreshold] = [
    RenalThreshold(
        substance_id="metformin", egfr_threshold=30, action="contraindicated",
        guidance="do not initiate; discontinue if eGFR falls below 30 mL/min/1.73m2, risk of lactic acidosis",
        source_citation=_label("metformin"),
    ),
    RenalThreshold(
        substance_id="digoxin", egfr_threshold=60, action="reduce_dose",
        guidance="reduce maintenance dose and monitor serum levels as renal clearance falls",
        source_citation=_label("digoxin"),
    ),
    RenalThreshold(
        substance_id="gabapentin", egfr_threshold=60, action="reduce_dose",
        guidance="reduce total daily dose per the manufacturer's renal dosing table",
        source_citation=_label("gabapentin"),
    ),
    RenalThreshold(
        substance_id="allopurinol", egfr_threshold=60, action="reduce_dose",
        guidance="reduce starting dose in proportion to reduced renal function",
        source_citation=_label("allopurinol"),
    ),
    RenalThreshold(
        substance_id="memantine", egfr_threshold=30, action="reduce_dose",
        guidance="reduce target dose in severe renal impairment",
        source_citation=_label("memantine"),
    ),
    RenalThreshold(
        substance_id="tramadol", egfr_threshold=30, action="reduce_dose",
        guidance="extend dosing interval, active metabolite accumulates as clearance falls",
        source_citation=_label("tramadol"),
    ),
    RenalThreshold(
        substance_id="codeine", egfr_threshold=30, action="avoid",
        guidance="avoid or use with extreme caution, active metabolite accumulation risks toxicity",
        source_citation=_label("codeine"),
    ),
]
