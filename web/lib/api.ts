import type { ConsultState, DrugEntry, NodeEventEnvelope, Patient } from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

// Issued by the API when this browser starts its first consultation, and the
// only thing that opens that consultation again. Never put it in a URL.
const OWNER_TOKEN_KEY = "consilium.owner-token";

function ownerHeaders(): Record<string, string> {
  const token = localStorage.getItem(OWNER_TOKEN_KEY);
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export async function startConsult(
  patient: Patient,
  regimen: DrugEntry[],
): Promise<{ consult_id: string }> {
  const response = await fetch(`${API_BASE}/consults`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...ownerHeaders() },
    body: JSON.stringify({ patient, regimen, cost_ceiling: 5.0 }),
  });
  if (!response.ok) {
    throw new Error(`failed to start consult: ${response.status}`);
  }
  const { consult_id, owner_token } = await response.json();
  localStorage.setItem(OWNER_TOKEN_KEY, owner_token);
  return { consult_id };
}

export async function approveConsult(
  consultId: string,
  approved: boolean,
  annotation: string | null,
): Promise<{ consult_id: string }> {
  const response = await fetch(`${API_BASE}/consults/${consultId}/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...ownerHeaders() },
    body: JSON.stringify({ approved, annotation }),
  });
  if (!response.ok) {
    throw new Error(`failed to approve consult: ${response.status}`);
  }
  return response.json();
}

export async function revertConsult(consultId: string): Promise<void> {
  const response = await fetch(`${API_BASE}/consults/${consultId}/revert`, {
    method: "POST",
    headers: ownerHeaders(),
  });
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
  if (!localStorage.getItem(OWNER_TOKEN_KEY)) return [];
  const response = await fetch(`${API_BASE}/consults`, { headers: ownerHeaders() });
  if (!response.ok) {
    throw new Error(`failed to list consults: ${response.status}`);
  }
  return response.json();
}

export async function deleteConsult(consultId: string): Promise<void> {
  const response = await fetch(`${API_BASE}/consults/${consultId}`, {
    method: "DELETE",
    headers: ownerHeaders(),
  });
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

// Read with fetch rather than EventSource, which cannot send a header: the
// owner token would have to go in the URL, and from there into server logs.
export async function streamConsult(
  consultId: string,
  onEvent: (event: NodeEventEnvelope) => void,
): Promise<void> {
  const response = await fetch(`${API_BASE}/consults/${consultId}/stream`, {
    headers: ownerHeaders(),
  });
  if (!response.ok || !response.body) {
    throw new Error(`failed to open stream: ${response.status}`);
  }
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffered = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) throw new Error("stream ended early");
    buffered += value;
    const lines = buffered.split(/\r?\n/);
    buffered = lines.pop() ?? "";
    for (const line of lines) {
      if (!line.startsWith("data: ")) continue;
      const event = JSON.parse(line.slice("data: ".length)) as NodeEventEnvelope;
      onEvent(event);
      if (event.event === "complete" || event.event === "error") {
        await reader.cancel();
        return;
      }
    }
  }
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
