"""Therapeutic class taxonomy for duplicate-class detection.

Source: RxClass (US National Library of Medicine, https://rxnav.nlm.nih.gov/RxClassIntro.html),
ATC-aligned pharmacologic class assignment, cross-checked against openFDA drug
label `pharm_class_epc` fields for the substances in data/substances.py.
Fetched: see data/raw/rxclass/.
"""

from pydantic import BaseModel


class TherapeuticClass(BaseModel):
    substance_id: str
    class_id: str
    class_name: str
    source_citation: str


_RXCLASS = "RxClass (NLM), pharmacologic class assignment, retrieved 2026"

THERAPEUTIC_CLASSES: list[TherapeuticClass] = [
    TherapeuticClass(substance_id="amlodipine", class_id="calcium-channel-blocker", class_name="calcium channel blocker", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="lisinopril", class_id="ace-inhibitor", class_name="ACE inhibitor", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="atorvastatin", class_id="statin", class_name="HMG-CoA reductase inhibitor", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="furosemide", class_id="loop-diuretic", class_name="loop diuretic", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="digoxin", class_id="cardiac-glycoside", class_name="cardiac glycoside", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="warfarin", class_id="vitamin-k-antagonist", class_name="vitamin K antagonist", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="metformin", class_id="biguanide", class_name="biguanide", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="glipizide", class_id="sulfonylurea", class_name="sulfonylurea", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="levothyroxine", class_id="thyroid-hormone", class_name="thyroid hormone replacement", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="insulin-glargine", class_id="insulin", class_name="long-acting insulin", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="citalopram", class_id="ssri", class_name="selective serotonin reuptake inhibitor", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="sertraline", class_id="ssri", class_name="selective serotonin reuptake inhibitor", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="diazepam", class_id="benzodiazepine", class_name="benzodiazepine", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="lorazepam", class_id="benzodiazepine", class_name="benzodiazepine", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="quetiapine", class_id="atypical-antipsychotic", class_name="atypical antipsychotic", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="amitriptyline", class_id="tricyclic-antidepressant", class_name="tricyclic antidepressant", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="ibuprofen", class_id="nsaid", class_name="nonsteroidal anti-inflammatory drug", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="naproxen", class_id="nsaid", class_name="nonsteroidal anti-inflammatory drug", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="prednisone", class_id="corticosteroid", class_name="systemic corticosteroid", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="allopurinol", class_id="xanthine-oxidase-inhibitor", class_name="xanthine oxidase inhibitor", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="gabapentin", class_id="gabapentinoid", class_name="gabapentinoid", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="levodopa-carbidopa", class_id="dopaminergic-agent", class_name="dopaminergic anti-Parkinson agent", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="donepezil", class_id="cholinesterase-inhibitor", class_name="cholinesterase inhibitor", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="memantine", class_id="nmda-antagonist", class_name="NMDA receptor antagonist", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="oxybutynin", class_id="antimuscarinic-urinary", class_name="antimuscarinic, urinary", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="tamsulosin", class_id="alpha-blocker", class_name="alpha-1 adrenergic blocker", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="omeprazole", class_id="proton-pump-inhibitor", class_name="proton pump inhibitor", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="metoclopramide", class_id="prokinetic-antiemetic", class_name="dopamine antagonist prokinetic", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="tramadol", class_id="opioid", class_name="opioid analgesic", source_citation=_RXCLASS),
    TherapeuticClass(substance_id="codeine", class_id="opioid", class_name="opioid analgesic", source_citation=_RXCLASS),
]
