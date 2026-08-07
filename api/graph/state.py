"""ConsultState and all typed sub-models. The spine of the graph."""

import operator
from datetime import date, datetime
from typing import Annotated, Literal, NewType

from pydantic import BaseModel, ConfigDict, Field, model_validator


def merge_dicts[K, V](left: dict[K, V], right: dict[K, V]) -> dict[K, V]:
    """Reducer for fields multiple concurrent nodes each write one key of."""
    return {**left, **right}


# Reference types. Plain strings at runtime, distinct types for the checker,
# so a condition ref cannot be passed where a drug ref belongs.
ConsultId = NewType("ConsultId", str)
DrugRef = NewType("DrugRef", str)
ConditionRef = NewType("ConditionRef", str)
IndicationRef = NewType("IndicationRef", str)
SpecialtyId = NewType("SpecialtyId", str)
ChangeRef = NewType("ChangeRef", str)

ConsultStatus = Literal[
    "created", "running", "awaiting_signoff", "escalated", "completed", "failed"
]
Verdict = Literal["pass", "fail", "undetermined"]
Severity = Literal["high", "moderate", "low"]
RegimenAction = Literal["stop", "reduce", "substitute", "monitor"]
SignoffStatus = Literal["pending", "approved", "rejected"]
EventType = Literal["fall", "admission", "cognitive_concern"]
Sex = Literal["male", "female"]


class LabValue(BaseModel):
    value: float
    unit: str
    measured_at: date


class ClinicalEvent(BaseModel):
    type: EventType
    occurred_at: date
    description: str


class Condition(BaseModel):
    id: ConditionRef
    name: str
    active: bool


class Patient(BaseModel):
    age: int
    sex: Sex
    weight_kg: float
    egfr: float | None
    egfr_measured_at: date | None
    conditions: list[Condition]
    events: list[ClinicalEvent]
    labs: dict[str, LabValue | None]


class DrugEntry(BaseModel):
    id: DrugRef
    substance: str
    dose: float
    unit: str
    frequency: str
    route: str
    started: date
    prescriber_specialty: SpecialtyId
    indication_ref: IndicationRef | None


class AdvocatePosition(BaseModel):
    specialty: SpecialtyId
    defended: list[DrugRef]
    rationale: str
    guideline_refs: list[str]
    objections: list[str]


class Finding(BaseModel):
    """Only fail and undetermined verdicts. A pass produces no finding."""

    rule_id: str
    verdict: Verdict
    severity: Severity | None
    affected_drugs: list[DrugRef]
    evidence: str
    source_citation: str
    human_message: str
    missing_datum: str | None = None

    @model_validator(mode="after")
    def _check_verdict_severity(self) -> "Finding":
        if self.verdict == "pass":
            raise ValueError("a pass verdict never produces a Finding")
        if self.verdict == "fail" and self.severity is None:
            raise ValueError("a fail finding must carry a severity")
        if self.verdict == "undetermined" and self.severity is not None:
            raise ValueError("an undetermined finding has no severity")
        if self.verdict == "undetermined" and self.missing_datum is None:
            raise ValueError("an undetermined finding must name the missing datum")
        return self


class CheckRun(BaseModel):
    """One entry per check executed, regardless of outcome. Auditability."""

    rule_id: str
    scope: list[DrugRef]
    findings_raised: int
    duration_ms: float


class IndicationMapping(BaseModel):
    """The indication mapper's output. Never a Finding: no LLM produces a
    verdict, this is context handed to advocates, not an audited flag."""

    drug_ref: DrugRef
    condition_ref: ConditionRef | None
    rationale: str


class RegimenChange(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: ChangeRef
    drug_ref: DrugRef
    action: RegimenAction
    from_: str | None = Field(default=None, alias="from")
    to: str | None = None
    reason: str


class Proposal(BaseModel):
    id: str
    changes: list[RegimenChange]
    created_at: datetime


class TradeOff(BaseModel):
    change_ref: ChangeRef
    overrides: list[SpecialtyId]
    rationale: str


class CostEntry(BaseModel):
    node: str
    prompt_tokens: int
    completion_tokens: int
    cost_usd: float


class TimingEntry(BaseModel):
    node: str
    started_at: datetime
    ended_at: datetime | None
    duration_ms: float | None


class SignoffRequest(BaseModel):
    proposal_ref: str
    requested_at: datetime
    status: SignoffStatus
    annotation: str | None = None


class ConsultState(BaseModel):
    consult_id: ConsultId
    status: ConsultStatus
    created_at: datetime

    patient: Patient
    regimen: list[DrugEntry]
    specialties: list[SpecialtyId]
    positions: Annotated[dict[SpecialtyId, AdvocatePosition], merge_dicts] = Field(
        default_factory=dict
    )

    indication_mappings: Annotated[list[IndicationMapping], operator.add] = Field(
        default_factory=list
    )
    findings: Annotated[list[Finding], operator.add] = Field(default_factory=list)
    audit_log: Annotated[list[CheckRun], operator.add] = Field(default_factory=list)
    proposals: Annotated[list[Proposal], operator.add] = Field(default_factory=list)
    ledger: Annotated[list[TradeOff], operator.add] = Field(default_factory=list)
    coverage: Annotated[dict[ConditionRef, bool], merge_dicts] = Field(
        default_factory=dict
    )

    revision_count: int = 0
    # Set by signoff on a clinician rejection that still has revision budget
    # left; read by mediate as the next pass's starting feedback, then
    # cleared. None means no revision is pending: either nothing has been
    # rejected yet, or the last mediate pass already consumed the feedback.
    revision_feedback: str | None = None
    cost_ledger: Annotated[list[CostEntry], operator.add] = Field(default_factory=list)
    cost_ceiling: float
    timing: Annotated[list[TimingEntry], operator.add] = Field(default_factory=list)

    awaiting_signoff: SignoffRequest | None = None
    report: str | None = None

    @model_validator(mode="after")
    def _resolve_references(self) -> "ConsultState":
        drug_ids = {d.id for d in self.regimen}
        condition_ids = {c.id for c in self.patient.conditions}
        change_ids = {c.id for p in self.proposals for c in p.changes}
        proposal_ids = {p.id for p in self.proposals}
        specialty_ids = set(self.specialties)

        unresolved: list[str] = []

        def check(ref: str, valid: set, label: str) -> None:
            if ref not in valid:
                unresolved.append(f"{label} {ref!r} does not resolve")

        for drug in self.regimen:
            if drug.indication_ref is not None:
                check(drug.indication_ref, condition_ids, "indication_ref")

        for mapping in self.indication_mappings:
            check(mapping.drug_ref, drug_ids, "indication_mapping drug_ref")
            if mapping.condition_ref is not None:
                check(mapping.condition_ref, condition_ids, "indication_mapping condition_ref")

        for specialty, position in self.positions.items():
            check(specialty, specialty_ids, "position specialty")
            for drug_ref in position.defended:
                check(drug_ref, drug_ids, "defended drug_ref")

        for finding in self.findings:
            for drug_ref in finding.affected_drugs:
                check(drug_ref, drug_ids, "finding affected_drugs")

        for proposal in self.proposals:
            for change in proposal.changes:
                check(change.drug_ref, drug_ids, "change drug_ref")

        for trade_off in self.ledger:
            check(trade_off.change_ref, change_ids, "ledger change_ref")
            for specialty in trade_off.overrides:
                check(specialty, specialty_ids, "ledger overrides")

        for condition_ref in self.coverage:
            check(condition_ref, condition_ids, "coverage key")

        if self.awaiting_signoff is not None:
            check(self.awaiting_signoff.proposal_ref, proposal_ids, "awaiting_signoff.proposal_ref")

        if unresolved:
            raise ValueError("unresolved references: " + "; ".join(unresolved))
        return self
