// Mirrors the fields of api/graph/state.py needed for display. Not the full
// ConsultState: phase 0 only renders the regimen table and diff.

export type RegimenAction = "stop" | "reduce" | "substitute" | "monitor";

export interface DrugEntry {
  id: string;
  substance: string;
  dose: number;
  unit: string;
  frequency: string;
  route: string;
  started: string;
  prescriberSpecialty: string;
}

export interface RegimenChange {
  id: string;
  drugRef: string;
  action: RegimenAction;
  from: string | null;
  to: string | null;
  reason: string;
}

export type NodeEventEnvelope = {
  event: "node_update" | "snapshot" | "complete" | "error" | "interrupt";
  seq: number;
  node: string | null;
  data: unknown;
};
