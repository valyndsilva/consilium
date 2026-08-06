"""Known prescribing cascade pairs.

A prescribing cascade: a drug's side effect is misread as a new condition and
treated with a second drug, rather than the first drug being reconsidered.
Detecting one requires both drugs present with the trigger prescribed first.

Source: Rochon PA, Gurwitz JH. "Optimising drug treatment for elderly people:
the prescribing cascade." BMJ. 1997;315(7115):1096-1099, and subsequent
cascade-specific literature cited per entry.
"""

from pydantic import BaseModel


class CascadePair(BaseModel):
    trigger_substance_id: str
    cascade_substance_id: str
    mechanism: str
    source_citation: str


CASCADE_PAIRS: list[CascadePair] = [
    CascadePair(
        trigger_substance_id="metoclopramide",
        cascade_substance_id="levodopa-carbidopa",
        mechanism="metoclopramide-induced drug parkinsonism misdiagnosed as Parkinson's disease and treated with dopaminergic therapy",
        source_citation="Rochon & Gurwitz, BMJ 1997;315(7115):1096-1099",
    ),
    CascadePair(
        trigger_substance_id="oxybutynin",
        cascade_substance_id="donepezil",
        mechanism="anticholinergic-induced cognitive decline misdiagnosed as dementia progression and treated with a cholinesterase inhibitor, which the anticholinergic then blunts",
        source_citation="Gill SS et al., 'A prescribing cascade involving cholinesterase inhibitors and anticholinergic drugs.' Arch Intern Med. 2005;165(7):808-813",
    ),
    CascadePair(
        trigger_substance_id="ibuprofen",
        cascade_substance_id="amlodipine",
        mechanism="NSAID-induced fluid retention and blood pressure rise misread as new or worsening hypertension and treated by adding an antihypertensive",
        source_citation="Rochon & Gurwitz, BMJ 1997;315(7115):1096-1099",
    ),
    CascadePair(
        trigger_substance_id="amlodipine",
        cascade_substance_id="furosemide",
        mechanism="calcium channel blocker-induced peripheral oedema treated with a diuretic instead of reducing or switching the calcium channel blocker",
        source_citation="Rochon & Gurwitz, BMJ 1997;315(7115):1096-1099",
    ),
]
