"use client";

import { useState } from "react";
import type { Proposal, TradeOff } from "@/lib/types";

export function SignoffModal({
  proposal,
  ledger,
  onDecide,
}: {
  proposal: Proposal;
  ledger: TradeOff[];
  onDecide: (approved: boolean, annotation: string | null) => void;
}) {
  const [annotation, setAnnotation] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function decide(approved: boolean) {
    setSubmitting(true);
    onDecide(approved, annotation.trim() || null);
  }

  return (
    <div className="fixed inset-0 flex items-center justify-center bg-neutral-950/40 p-4">
      <div className="w-full max-w-lg border border-neutral-300 bg-neutral-50 p-6 dark:border-neutral-700 dark:bg-neutral-950">
        <h2 className="text-sm font-medium">sign-off required</h2>
        <p className="mt-1 text-xs text-neutral-500 dark:text-neutral-400">
          state is persisted. the consultation resumes on return, even after closing this.
        </p>

        <div className="mt-4 flex flex-col gap-2 text-sm">
          {proposal.changes.map((change) => (
            <div key={change.id} className="border-l-2 border-neutral-300 pl-2 dark:border-neutral-700">
              <p className="font-mono text-xs tabular-nums">
                {change.action} {change.drug_ref}
                {change.from && change.to ? ` ${change.from} → ${change.to}` : ""}
              </p>
              <p className="text-xs text-neutral-600 dark:text-neutral-400">{change.reason}</p>
            </div>
          ))}
        </div>

        {ledger.length > 0 && (
          <div className="mt-4">
            <h3 className="text-xs uppercase tracking-wide text-neutral-500 dark:text-neutral-400">
              overrides specialist positions
            </h3>
            <ul className="mt-1 flex flex-col gap-1 text-xs text-neutral-600 dark:text-neutral-400">
              {ledger.map((entry) => (
                <li key={entry.change_ref}>{entry.overrides.join(", ")}: {entry.rationale}</li>
              ))}
            </ul>
          </div>
        )}

        <p className="mt-4 text-xs text-neutral-600 dark:text-neutral-400">
          coverage floor: passing — every active condition remains treated
        </p>

        <label className="mt-4 flex flex-col gap-1 text-xs">
          annotation (optional)
          <textarea
            value={annotation}
            onChange={(e) => setAnnotation(e.target.value)}
            rows={2}
            className="border border-neutral-300 bg-transparent px-2 py-1 text-sm dark:border-neutral-700"
          />
        </label>

        <div className="mt-4 flex gap-2">
          <button
            onClick={() => decide(true)}
            disabled={submitting}
            className="border border-neutral-900 px-4 py-1.5 text-sm font-medium disabled:opacity-40 dark:border-neutral-100"
          >
            approve
          </button>
          <button
            onClick={() => decide(false)}
            disabled={submitting}
            className="border border-neutral-300 px-4 py-1.5 text-sm disabled:opacity-40 dark:border-neutral-700"
          >
            reject
          </button>
        </div>
      </div>
    </div>
  );
}
