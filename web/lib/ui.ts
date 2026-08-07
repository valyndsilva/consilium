// Shared style tokens for the phase 6+ visual direction: cards with real
// elevation and rounded corners, severity as a legible badge. See
// docs/DESIGN.md's "Visual direction" section. Kept here because the same
// card and badge shapes repeat across the consultation screen, the landing
// page and their sub-components.

export const CARD =
  "rounded-lg border border-neutral-200 bg-white shadow-sm dark:border-neutral-800 dark:bg-neutral-900";

export const CARD_PADDED = `${CARD} p-5`;

export type Severity = "high" | "moderate" | "low" | "undetermined";

export const SEVERITY_BADGE: Record<Severity, string> = {
  high: "border-red-200 bg-red-50 text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300",
  moderate:
    "border-amber-200 bg-amber-50 text-amber-700 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-300",
  low: "border-neutral-200 bg-neutral-100 text-neutral-600 dark:border-neutral-700 dark:bg-neutral-800 dark:text-neutral-300",
  undetermined:
    "border-blue-200 bg-blue-50 text-blue-700 dark:border-blue-900 dark:bg-blue-950/40 dark:text-blue-300",
};

// Sentence case throughout, per docs/DESIGN.md's copy rule, including
// badges: no uppercase transform here, so callers must pass already-correct
// lowercase text (see formatStatus below for values with underscores).
export const BADGE_BASE =
  "inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium";

export function formatStatus(status: string): string {
  return status.replace(/_/g, " ");
}

export const STATUS_BADGE: Record<string, string> = {
  created: "border-neutral-200 bg-neutral-100 text-neutral-600 dark:border-neutral-700 dark:bg-neutral-800 dark:text-neutral-300",
  running: "border-blue-200 bg-blue-50 text-blue-700 dark:border-blue-900 dark:bg-blue-950/40 dark:text-blue-300",
  awaiting_signoff: "border-amber-200 bg-amber-50 text-amber-700 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-300",
  escalated: "border-red-200 bg-red-50 text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300",
  completed: "border-emerald-200 bg-emerald-50 text-emerald-700 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-300",
  failed: "border-red-200 bg-red-50 text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300",
};
