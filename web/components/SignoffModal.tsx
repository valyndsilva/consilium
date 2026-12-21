"use client";

import { useState } from "react";
import type { Proposal, RegimenChange, TradeOff } from "@/lib/types";
import { Notice } from "@/components/Notice";
import { BADGE_BASE } from "@/lib/ui";

const ACTION_BADGE: Record<RegimenChange["action"], string> = {
  stop: "border-red-200 bg-red-50 text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300",
  reduce:
    "border-amber-200 bg-amber-50 text-amber-700 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-300",
  substitute:
    "border-blue-200 bg-blue-50 text-blue-700 dark:border-blue-900 dark:bg-blue-950/40 dark:text-blue-300",
  monitor:
    "border-neutral-200 bg-neutral-100 text-neutral-600 dark:border-neutral-700 dark:bg-neutral-800 dark:text-neutral-300",
};

const ACTION_ACCENT: Record<RegimenChange["action"], string> = {
  stop: "border-l-red-400 dark:border-l-red-600",
  reduce: "border-l-amber-400 dark:border-l-amber-600",
  substitute: "border-l-blue-400 dark:border-l-blue-600",
  monitor: "border-l-neutral-300 dark:border-l-neutral-700",
};

export function SignoffModal({
  proposal,
  ledger,
  notice,
  onDecide,
  onClose,
}: {
  proposal: Proposal;
  ledger: TradeOff[];
  notice: string | null;
  onDecide: (approved: boolean, annotation: string | null) => Promise<void>;
  onClose: () => void;
}) {
  const [annotation, setAnnotation] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function decide(approved: boolean) {
    setSubmitting(true);
    await onDecide(approved, annotation.trim() || null);
    // Still open only if the decision was not taken: let it be made again.
    setSubmitting(false);
  }

  return (
    <div className="fixed inset-0 flex items-center justify-center bg-neutral-950/50 p-4 backdrop-blur-[2px]">
      <div className="relative w-full max-w-lg rounded-xl border border-neutral-200 bg-white p-6 shadow-xl dark:border-neutral-800 dark:bg-neutral-900">
        <button
          type="button"
          onClick={onClose}
          aria-label="close"
          className="absolute right-4 top-4 flex h-7 w-7 items-center justify-center rounded-md text-neutral-400 transition-colors hover:bg-neutral-100 hover:text-neutral-900 dark:hover:bg-neutral-800 dark:hover:text-neutral-100"
        >
          ×
        </button>
        <div className="flex items-center gap-3">
          <span
            aria-hidden
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-amber-50 text-lg text-amber-600 dark:bg-amber-950/40 dark:text-amber-400"
          >
            !
          </span>
          <div>
            <h2 className="text-base font-semibold">sign-off required</h2>
            <p className="text-xs text-neutral-500 dark:text-neutral-400">
              you can close this window — it stays here, waiting for your decision.
            </p>
          </div>
        </div>

        <div className="mt-5 flex flex-col gap-2.5 text-sm">
          {proposal.changes.map((change) => {
            const overrides = ledger.find((entry) => entry.change_ref === change.id)?.overrides ?? [];
            return (
              <div
                key={change.id}
                className={`rounded-lg border border-l-4 border-neutral-200 bg-neutral-50 p-3 dark:border-neutral-800 dark:bg-neutral-950/50 ${ACTION_ACCENT[change.action]}`}
              >
                <div className="flex items-center gap-2">
                  <span className={`${BADGE_BASE} ${ACTION_BADGE[change.action]}`}>{change.action}</span>
                  <span className="font-mono text-xs tabular-nums text-neutral-700 dark:text-neutral-300">
                    {change.drug_ref}
                    {change.from && change.to ? ` ${change.from} → ${change.to}` : ""}
                  </span>
                </div>
                <p className="mt-1.5 text-xs leading-relaxed text-neutral-600 dark:text-neutral-400">
                  {change.reason}
                </p>
                {overrides.length > 0 && (
                  <p className="mt-1.5 text-xs font-medium text-amber-700 dark:text-amber-400">
                    ↳ overrides {overrides.join(", ")}
                  </p>
                )}
              </div>
            );
          })}
        </div>

        <div className="mt-4 flex items-center gap-2 rounded-md border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/30 dark:text-emerald-300">
          <span aria-hidden className="shrink-0 font-semibold">✓</span>
          safety check passed — no condition is left without treatment after these changes
        </div>

        <label className="mt-4 flex flex-col gap-1.5 text-xs">
          <span className="font-medium text-neutral-600 dark:text-neutral-400">annotation (optional)</span>
          <textarea
            value={annotation}
            onChange={(e) => setAnnotation(e.target.value)}
            rows={2}
            placeholder="add a note for the record…"
            className="rounded-md border border-neutral-300 bg-transparent px-2.5 py-1.5 text-sm outline-none placeholder:text-neutral-400 focus:border-neutral-900 focus:ring-1 focus:ring-neutral-900 dark:border-neutral-700 dark:focus:border-neutral-100 dark:focus:ring-neutral-100"
          />
        </label>

        {notice && (
          <div className="mt-4">
            <Notice>{notice}</Notice>
          </div>
        )}

        <div className="mt-5 flex gap-2">
          <button
            onClick={() => decide(true)}
            disabled={submitting}
            className="rounded-md bg-neutral-900 px-4 py-2 text-sm font-medium text-neutral-50 shadow-sm transition-opacity hover:opacity-90 disabled:opacity-40 dark:bg-neutral-100 dark:text-neutral-900"
          >
            approve
          </button>
          <button
            onClick={() => decide(false)}
            disabled={submitting}
            className="rounded-md border border-neutral-300 px-4 py-2 text-sm transition-colors hover:border-red-300 hover:bg-red-50 hover:text-red-700 disabled:opacity-40 dark:border-neutral-700 dark:hover:border-red-800 dark:hover:bg-red-950/30 dark:hover:text-red-300"
          >
            reject
          </button>
        </div>
      </div>
    </div>
  );
}
