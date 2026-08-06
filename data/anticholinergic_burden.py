"""Anticholinergic Cognitive Burden (ACB) scale scores.

Score 1: possible anticholinergic activity. Score 2: moderate, evidence of
biological antagonism. Score 3: definite, established clinically relevant
anticholinergic effect. A cumulative score of 3 or more across a regimen is
associated with cognitive impairment in the source literature.

This is a representative subset of the published scale limited to substances
in data/substances.py. Notably absent: quetiapine, which has clinically
recognised anticholinergic activity but no score in the source scale as
transcribed here. See data/README.md.

Source: Boustani M, Campbell N, Munger S, Maidment I, Fox C. "Impact of
anticholinergics on the aging brain: a review and practical application."
Aging Health. 2008;4(3):311-320. (the Anticholinergic Cognitive Burden scale,
Aging Brain Care / Indiana University Center for Aging Research)
"""

from pydantic import BaseModel


class AnticholinergicScore(BaseModel):
    substance_id: str
    score: int  # 1 | 2 | 3
    source_citation: str


_ACB_2008 = "Boustani et al., Anticholinergic Cognitive Burden scale, Aging Health 2008;4(3):311-320"

ANTICHOLINERGIC_SCORES: list[AnticholinergicScore] = [
    AnticholinergicScore(substance_id="amitriptyline", score=3, source_citation=_ACB_2008),
    AnticholinergicScore(substance_id="oxybutynin", score=3, source_citation=_ACB_2008),
    AnticholinergicScore(substance_id="warfarin", score=1, source_citation=_ACB_2008),
    AnticholinergicScore(substance_id="digoxin", score=1, source_citation=_ACB_2008),
    AnticholinergicScore(substance_id="furosemide", score=1, source_citation=_ACB_2008),
    AnticholinergicScore(substance_id="prednisone", score=1, source_citation=_ACB_2008),
]
