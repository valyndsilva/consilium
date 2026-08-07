import type { ConsultState, DrugEntry, NodeEventEnvelope, Patient } from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

export async function startConsult(
  patient: Patient,
  regimen: DrugEntry[],
): Promise<{ consult_id: string }> {
  const response = await fetch(`${API_BASE}/consults`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ patient, regimen, cost_ceiling: 5.0 }),
  });
  if (!response.ok) {
    throw new Error(`failed to start consult: ${response.status}`);
  }
  return response.json();
}

export async function approveConsult(
  consultId: string,
  approved: boolean,
  annotation: string | null,
): Promise<{ consult_id: string }> {
  const response = await fetch(`${API_BASE}/consults/${consultId}/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ approved, annotation }),
  });
  if (!response.ok) {
    throw new Error(`failed to approve consult: ${response.status}`);
  }
  return response.json();
}

export async function revertConsult(consultId: string): Promise<void> {
  const response = await fetch(`${API_BASE}/consults/${consultId}/revert`, { method: "POST" });
  if (!response.ok) {
    throw new Error(`failed to revert consult: ${response.status}`);
  }
}

export interface ConsultSummary {
  consult_id: string;
  status: string;
  created_at: string;
}

export async function listConsults(): Promise<ConsultSummary[]> {
  const response = await fetch(`${API_BASE}/consults`);
  if (!response.ok) {
    throw new Error(`failed to list consults: ${response.status}`);
  }
  return response.json();
}

export async function deleteConsult(consultId: string): Promise<void> {
  const response = await fetch(`${API_BASE}/consults/${consultId}`, { method: "DELETE" });
  if (!response.ok) {
    throw new Error(`failed to delete consult: ${response.status}`);
  }
}

export async function fetchConsultSnapshot(consultId: string): Promise<ConsultState | null> {
  // The stream endpoint always yields a snapshot event first; read just
  // that instead of parsing the whole SSE body for a one-shot fetch.
  let snapshot: ConsultState | null = null;
  await streamConsult(consultId, (event) => {
    if (event.event === "snapshot") {
      snapshot = event.data as ConsultState;
    }
  });
  return snapshot;
}

export function streamConsult(
  consultId: string,
  onEvent: (event: NodeEventEnvelope) => void,
): Promise<void> {
  return new Promise((resolve, reject) => {
    const source = new EventSource(`${API_BASE}/consults/${consultId}/stream`);
    source.addEventListener("node_update", (rawEvent) => {
      const event = JSON.parse((rawEvent as MessageEvent).data) as NodeEventEnvelope;
      onEvent(event);
      if (event.event === "complete" || event.event === "error") {
        source.close();
        resolve();
      }
    });
    source.onerror = () => {
      source.close();
      reject(new Error("stream connection failed"));
    };
  });
}

const LIST_FIELDS: (keyof ConsultState)[] = [
  "findings", "audit_log", "indication_mappings", "cost_ledger", "timing", "proposals", "ledger",
];
const DICT_FIELDS: (keyof ConsultState)[] = ["positions", "coverage"];

export function mergeConsultState(
  base: ConsultState,
  update: Partial<ConsultState>,
): ConsultState {
  const next: ConsultState = { ...base };
  for (const [key, value] of Object.entries(update)) {
    const field = key as keyof ConsultState;
    if (LIST_FIELDS.includes(field) && Array.isArray(value)) {
      (next[field] as unknown[]) = [...(base[field] as unknown[]), ...value];
    } else if (DICT_FIELDS.includes(field) && typeof value === "object") {
      (next[field] as object) = { ...(base[field] as object), ...value };
    } else {
      (next[field] as unknown) = value;
    }
  }
  return next;
}
