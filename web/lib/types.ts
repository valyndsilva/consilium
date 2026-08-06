// Mirrors api/graph/state.py. Only what the UI renders, not a 1:1 port.

export interface Condition {
  id: string;
  name: string;
  active: boolean;
}

export interface ClinicalEvent {
  type: "fall" | "admission" | "cognitive_concern";
  occurred_at: string;
  description: string;
}

export interface LabValue {
  value: number;
  unit: string;
  measured_at: string;
}

export interface Patient {
  age: number;
  sex: "male" | "female";
  weight_kg: number;
  egfr: number | null;
  egfr_measured_at: string | null;
  conditions: Condition[];
  events: ClinicalEvent[];
  labs: Record<string, LabValue | null>;
}

export interface DrugEntry {
  id: string;
  substance: string;
  dose: number;
  unit: string;
  frequency: string;
  route: string;
  started: string;
  prescriber_specialty: string;
  indication_ref: string | null;
}

export interface AdvocatePosition {
  specialty: string;
  defended: string[];
  rationale: string;
  guideline_refs: string[];
  objections: string[];
}

export type Verdict = "pass" | "fail" | "undetermined";
export type Severity = "high" | "moderate" | "low" | null;

export interface Finding {
  rule_id: string;
  verdict: Verdict;
  severity: Severity;
  affected_drugs: string[];
  evidence: string;
  source_citation: string;
  human_message: string;
  missing_datum: string | null;
}

export interface CheckRun {
  rule_id: string;
  scope: string[];
  findings_raised: number;
  duration_ms: number;
}

export interface RegimenChange {
  id: string;
  drug_ref: string;
  action: "stop" | "reduce" | "substitute" | "monitor";
  from: string | null;
  to: string | null;
  reason: string;
}

export interface Proposal {
  id: string;
  changes: RegimenChange[];
  created_at: string;
}

export interface TradeOff {
  change_ref: string;
  overrides: string[];
  rationale: string;
}

export interface CostEntry {
  node: string;
  prompt_tokens: number;
  completion_tokens: number;
  cost_usd: number;
}

export interface TimingEntry {
  node: string;
  started_at: string;
  ended_at: string | null;
  duration_ms: number | null;
}

export interface SignoffRequest {
  proposal_ref: string;
  requested_at: string;
  status: "pending" | "approved" | "rejected";
  annotation: string | null;
}

export type ConsultStatus =
  | "created"
  | "running"
  | "awaiting_signoff"
  | "escalated"
  | "completed"
  | "failed";

export interface ConsultState {
  consult_id: string;
  status: ConsultStatus;
  created_at: string;
  patient: Patient;
  regimen: DrugEntry[];
  specialties: string[];
  positions: Record<string, AdvocatePosition>;
  indication_mappings: { drug_ref: string; condition_ref: string | null; rationale: string }[];
  findings: Finding[];
  audit_log: CheckRun[];
  proposals: Proposal[];
  ledger: TradeOff[];
  coverage: Record<string, boolean>;
  revision_count: number;
  cost_ledger: CostEntry[];
  cost_ceiling: number;
  timing: TimingEntry[];
  awaiting_signoff: SignoffRequest | null;
  report: string | null;
}

export type NodeEventEnvelope = {
  event: "node_update" | "snapshot" | "complete" | "error" | "interrupt";
  seq: number;
  node: string | null;
  data: unknown;
};
