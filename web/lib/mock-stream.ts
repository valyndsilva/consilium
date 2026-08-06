import type { NodeEventEnvelope } from "./types";

// Replays a canned node sequence with delays so the streaming path is
// exercised before real nodes exist. Phase 5 swaps this for the live
// GET /consults/{id}/stream endpoint.
const CANNED_SEQUENCE: Omit<NodeEventEnvelope, "seq">[] = [
  { event: "node_update", node: "extract", data: { status: "running" } },
  { event: "node_update", node: "review", data: { status: "running" } },
  { event: "node_update", node: "done", data: { status: "completed" } },
  { event: "complete", node: null, data: {} },
];

export async function* mockConsultStream(
  delayMs = 700,
): AsyncGenerator<NodeEventEnvelope> {
  let seq = 0;
  for (const entry of CANNED_SEQUENCE) {
    await new Promise((resolve) => setTimeout(resolve, delayMs));
    seq += 1;
    yield { ...entry, seq };
  }
}
