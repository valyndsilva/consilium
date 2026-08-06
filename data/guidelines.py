"""Specialty prescribing guideline excerpts for advocate retrieval.

Not the seven deterministic datasets: this corpus backs guideline retrieval,
a tool the advocate calls for supporting citations, not a check the auditor
runs. Scoped to the specialties and substances in data/substances.py.
"""

from pydantic import BaseModel


class GuidelineExcerpt(BaseModel):
    id: str
    specialty: str
    topic: str
    text: str
    source_citation: str


GUIDELINE_EXCERPTS: list[GuidelineExcerpt] = [
    GuidelineExcerpt(
        id="cardiology-htn-first-line",
        specialty="cardiology", topic="hypertension",
        text="In patients aged 55 or over, offer a calcium-channel blocker as first-line antihypertensive treatment. Offer an ACE inhibitor or ARB first-line in younger patients.",
        source_citation="NICE guideline NG136, Hypertension in adults: diagnosis and management",
    ),
    GuidelineExcerpt(
        id="cardiology-hf-diuretics",
        specialty="cardiology", topic="heart failure",
        text="Loop diuretics are recommended to relieve congestion in patients with heart failure with reduced ejection fraction; titrate to the lowest dose needed to maintain euvolemia once symptoms are controlled.",
        source_citation="2022 AHA/ACC/HFSA Guideline for the Management of Heart Failure",
    ),
    GuidelineExcerpt(
        id="endocrinology-t2dm-metformin",
        specialty="endocrinology", topic="type 2 diabetes",
        text="Metformin remains first-line pharmacologic therapy for type 2 diabetes. It is contraindicated at eGFR below 30 mL/min/1.73m2 and should be used with caution and reduced dose between 30 and 45.",
        source_citation="American Diabetes Association, Standards of Care in Diabetes 2024",
    ),
    GuidelineExcerpt(
        id="endocrinology-sulfonylurea-hypoglycemia",
        specialty="endocrinology", topic="type 2 diabetes",
        text="Sulfonylureas carry a substantially increased hypoglycemia risk in older adults. Deprescribing should be considered when tight glycemic control no longer provides net benefit relative to that risk.",
        source_citation="American Diabetes Association, Standards of Care in Diabetes 2024",
    ),
    GuidelineExcerpt(
        id="psychiatry-ssri-first-line",
        specialty="psychiatry", topic="depression",
        text="SSRIs are recommended as first-line pharmacotherapy for major depressive disorder. When response is inadequate, switching within or across class is preferred over adding a second agent of the same class.",
        source_citation="American Psychiatric Association Practice Guideline for the Treatment of Patients with Major Depressive Disorder",
    ),
    GuidelineExcerpt(
        id="psychiatry-benzodiazepine-avoid",
        specialty="psychiatry", topic="insomnia and anxiety",
        text="Avoid benzodiazepines for treatment of insomnia, agitation or delirium in older adults. Older adults have increased sensitivity and slower metabolism, raising the risk of cognitive impairment, delirium, falls and fractures.",
        source_citation="American Geriatrics Society, Beers Criteria for Potentially Inappropriate Medication Use in Older Adults, 2023 update",
    ),
    GuidelineExcerpt(
        id="psychiatry-antipsychotic-dementia-warning",
        specialty="psychiatry", topic="behavioural disturbance in dementia",
        text="Antipsychotic medications carry a boxed warning for increased mortality in older adults with dementia-related psychosis. Use is recommended only after non-pharmacologic approaches have failed.",
        source_citation="FDA boxed warning, atypical antipsychotics",
    ),
    GuidelineExcerpt(
        id="rheumatology-nsaid-caution",
        specialty="rheumatology", topic="osteoarthritis",
        text="Oral NSAIDs are conditionally recommended for osteoarthritis but should be used with caution in patients with chronic kidney disease, heart failure, or a history of gastrointestinal bleeding. Topical NSAIDs are preferred where feasible.",
        source_citation="American College of Rheumatology / Arthritis Foundation Guideline for the Management of Osteoarthritis",
    ),
    GuidelineExcerpt(
        id="rheumatology-gout-allopurinol",
        specialty="rheumatology", topic="gout",
        text="Allopurinol is recommended as first-line urate-lowering therapy for gout. Start at a low dose, particularly in patients with reduced renal function, and titrate to a target serum urate level.",
        source_citation="American College of Rheumatology Guideline for the Management of Gout",
    ),
    GuidelineExcerpt(
        id="neurology-parkinsons-levodopa",
        specialty="neurology", topic="Parkinson's disease",
        text="Levodopa-carbidopa remains the most effective symptomatic therapy for Parkinson's disease motor symptoms. Long-term use requires monitoring for motor fluctuations and dyskinesia.",
        source_citation="American Academy of Neurology Practice Guideline, Parkinson's disease treatment",
    ),
    GuidelineExcerpt(
        id="neurology-cholinesterase-inhibitor-review",
        specialty="neurology", topic="dementia",
        text="Cholinesterase inhibitors provide modest symptomatic benefit in Alzheimer's disease. Benefit should be reassessed periodically, and deprescribing considered when no clear benefit is apparent or when anticholinergic burden from other medications is high.",
        source_citation="American Academy of Neurology Practice Guideline, dementia management",
    ),
    GuidelineExcerpt(
        id="urology-bph-alpha-blocker",
        specialty="urology", topic="benign prostatic hyperplasia",
        text="Alpha-blockers are recommended first-line for moderate to severe lower urinary tract symptoms attributed to benign prostatic hyperplasia. Monitor for orthostatic hypotension, particularly when combined with antihypertensive therapy.",
        source_citation="American Urological Association Guideline, Benign Prostatic Hyperplasia",
    ),
    GuidelineExcerpt(
        id="urology-oab-antimuscarinic-caution",
        specialty="urology", topic="urinary incontinence",
        text="Antimuscarinics are effective for overactive bladder but should be used with caution in older adults given their anticholinergic cognitive effects. A beta-3 agonist is a reasonable alternative when anticholinergic burden is a concern.",
        source_citation="American Urological Association Guideline, Overactive Bladder",
    ),
    GuidelineExcerpt(
        id="gastroenterology-ppi-duration",
        specialty="gastroenterology", topic="gastro-oesophageal reflux",
        text="Proton pump inhibitors are effective for short-term treatment of gastro-oesophageal reflux disease. The need for therapy beyond eight weeks should be reassessed, and discontinuation should be tapered rather than abrupt.",
        source_citation="American College of Gastroenterology Clinical Guideline for the Management of GERD",
    ),
    GuidelineExcerpt(
        id="pain-management-opioid-lowest-dose",
        specialty="pain-management", topic="chronic pain",
        text="Opioids should be prescribed at the lowest effective dose. Combining opioids with benzodiazepines substantially increases the risk of respiratory depression and should be avoided where possible.",
        source_citation="CDC Clinical Practice Guideline for Prescribing Opioids for Pain",
    ),
    GuidelineExcerpt(
        id="pain-management-tramadol-ssri-caution",
        specialty="pain-management", topic="chronic pain",
        text="Tramadol should be used with caution in patients taking SSRIs due to increased risk of serotonin syndrome and seizure, and with caution in renal impairment due to accumulation of the active metabolite.",
        source_citation="American Geriatrics Society, Beers Criteria for Potentially Inappropriate Medication Use in Older Adults, 2023 update",
    ),
]
