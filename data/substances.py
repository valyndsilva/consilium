"""The fixed drug palette phase 1 covers and phase 3 fixtures draw from.

Not an exhaustive formulary. Chosen to span the specialties and deprescribing
patterns (renal-critical dosing, anticholinergic burden, duplicate classes,
prescribing cascades, high-risk interactions) the auditor needs fixture
coverage for. See data/README.md for what is deliberately out of scope.
"""

from pydantic import BaseModel


class Substance(BaseModel):
    id: str
    name: str
    typical_prescriber_specialty: str


SUBSTANCES: list[Substance] = [
    # cardiology
    Substance(id="amlodipine", name="amlodipine", typical_prescriber_specialty="cardiology"),
    Substance(id="lisinopril", name="lisinopril", typical_prescriber_specialty="cardiology"),
    Substance(id="atorvastatin", name="atorvastatin", typical_prescriber_specialty="cardiology"),
    Substance(id="furosemide", name="furosemide", typical_prescriber_specialty="cardiology"),
    Substance(id="digoxin", name="digoxin", typical_prescriber_specialty="cardiology"),
    Substance(id="warfarin", name="warfarin", typical_prescriber_specialty="cardiology"),
    # endocrinology
    Substance(id="metformin", name="metformin", typical_prescriber_specialty="endocrinology"),
    Substance(id="glipizide", name="glipizide", typical_prescriber_specialty="endocrinology"),
    Substance(id="levothyroxine", name="levothyroxine", typical_prescriber_specialty="endocrinology"),
    Substance(id="insulin-glargine", name="insulin glargine", typical_prescriber_specialty="endocrinology"),
    # psychiatry
    Substance(id="citalopram", name="citalopram", typical_prescriber_specialty="psychiatry"),
    Substance(id="sertraline", name="sertraline", typical_prescriber_specialty="psychiatry"),
    Substance(id="diazepam", name="diazepam", typical_prescriber_specialty="psychiatry"),
    Substance(id="lorazepam", name="lorazepam", typical_prescriber_specialty="psychiatry"),
    Substance(id="quetiapine", name="quetiapine", typical_prescriber_specialty="psychiatry"),
    Substance(id="amitriptyline", name="amitriptyline", typical_prescriber_specialty="psychiatry"),
    # rheumatology
    Substance(id="ibuprofen", name="ibuprofen", typical_prescriber_specialty="rheumatology"),
    Substance(id="naproxen", name="naproxen", typical_prescriber_specialty="rheumatology"),
    Substance(id="prednisone", name="prednisone", typical_prescriber_specialty="rheumatology"),
    Substance(id="allopurinol", name="allopurinol", typical_prescriber_specialty="rheumatology"),
    # neurology
    Substance(id="gabapentin", name="gabapentin", typical_prescriber_specialty="neurology"),
    Substance(id="levodopa-carbidopa", name="levodopa-carbidopa", typical_prescriber_specialty="neurology"),
    Substance(id="donepezil", name="donepezil", typical_prescriber_specialty="neurology"),
    Substance(id="memantine", name="memantine", typical_prescriber_specialty="neurology"),
    # urology
    Substance(id="oxybutynin", name="oxybutynin", typical_prescriber_specialty="urology"),
    Substance(id="tamsulosin", name="tamsulosin", typical_prescriber_specialty="urology"),
    # gastroenterology
    Substance(id="omeprazole", name="omeprazole", typical_prescriber_specialty="gastroenterology"),
    Substance(id="metoclopramide", name="metoclopramide", typical_prescriber_specialty="gastroenterology"),
    # pain management
    Substance(id="tramadol", name="tramadol", typical_prescriber_specialty="pain-management"),
    Substance(id="codeine", name="codeine", typical_prescriber_specialty="pain-management"),
]

SUBSTANCE_IDS: frozenset[str] = frozenset(s.id for s in SUBSTANCES)
