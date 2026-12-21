"use client";

import { useEffect, useState } from "react";
import { deleteConsult, listConsults, type ConsultSummary } from "@/lib/api";
import { BADGE_BASE, CARD, formatStatus, STATUS_BADGE } from "@/lib/ui";

export default function ConsultsPage() {
  const [consults, setConsults] = useState<ConsultSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [deleting, setDeleting] = useState<string | null>(null);

  useEffect(() => {
    listConsults()
      .then((rows) => {
        // Pending sign-offs need a clinician's attention; surface them
        // first rather than letting them blend into a chronological list.
        const sorted = [...rows].sort((a, b) => {
          const aPending = a.status === "awaiting_signoff" ? 0 : 1;
          const bPending = b.status === "awaiting_signoff" ? 0 : 1;
          return aPending - bPending;
        });
        setConsults(sorted);
      })
      .catch(() => setError("could not load consultations. is the API running on :8000?"));
  }, []);

  async function handleDelete(consultId: string) {
    if (!confirm(`delete ${consultId}? this cannot be undone.`)) return;
    setDeleting(consultId);
    try {
      await deleteConsult(consultId);
      setConsults((prev) => prev?.filter((c) => c.consult_id !== consultId) ?? null);
    } catch {
      setError(`could not delete ${consultId}.`);
    } finally {
      setDeleting(null);
    }
  }

  return (
    <div className="min-h-full bg-neutral-50 font-sans text-neutral-900 dark:bg-neutral-950 dark:text-neutral-100">
      <nav className="border-b border-neutral-200 bg-white dark:border-neutral-800 dark:bg-neutral-900/50">
        <div className="mx-auto flex max-w-4xl items-center justify-between px-8 py-4">
          <a
            href="/"
            className="flex items-center gap-2 text-lg font-semibold tracking-tight text-neutral-950 no-underline hover:text-neutral-600 dark:text-neutral-50 dark:hover:text-neutral-300"
          >
            <span aria-hidden>←</span> consilium
          </a>
        </div>
      </nav>

      <div className="mx-auto flex max-w-4xl flex-col gap-6 px-8 py-8">
        <h1 className="text-xl font-semibold">consultations</h1>

        {error && <p className="text-sm text-red-700 dark:text-red-400">{error}</p>}

        {!error && !consults && (
          <p className="text-sm text-neutral-500 dark:text-neutral-400">loading…</p>
        )}

        {consults && consults.length === 0 && (
          <p className={`${CARD} px-4 py-8 text-center text-sm text-neutral-500 dark:text-neutral-400`}>
            no consultations started in this browser yet
          </p>
        )}

        {consults && consults.length > 0 && (
          <ul className="flex flex-col gap-2">
            {consults.map((c) => {
              const pending = c.status === "awaiting_signoff";
              return (
              <li
                key={c.consult_id}
                className={`${CARD} flex items-center justify-between p-4 transition-colors hover:border-neutral-300 dark:hover:border-neutral-700 ${
                  pending ? "border-amber-300 dark:border-amber-800" : ""
                }`}
              >
                <a href={`/consult/${c.consult_id}`} className="flex flex-1 items-center gap-4 no-underline">
                  <span className="font-mono text-sm text-neutral-700 dark:text-neutral-300">
                    {c.consult_id}
                  </span>
                  <span className="text-xs text-neutral-500 dark:text-neutral-400">
                    {new Date(c.created_at).toLocaleString()}
                  </span>
                  <span className={`${BADGE_BASE} ${STATUS_BADGE[c.status] ?? STATUS_BADGE.created}`}>
                    {formatStatus(c.status)}
                  </span>
                  {pending && (
                    <span className="text-xs font-medium text-amber-700 dark:text-amber-400">
                      needs your review
                    </span>
                  )}
                  <span aria-hidden className="ml-auto text-neutral-300 dark:text-neutral-600">
                    view →
                  </span>
                </a>
                <button
                  type="button"
                  onClick={() => handleDelete(c.consult_id)}
                  disabled={deleting === c.consult_id}
                  aria-label={`delete ${c.consult_id}`}
                  className="ml-4 shrink-0 rounded-md border border-transparent px-2 py-1 text-xs text-neutral-400 transition-colors hover:border-red-200 hover:bg-red-50 hover:text-red-700 disabled:opacity-40 dark:hover:border-red-900 dark:hover:bg-red-950/40 dark:hover:text-red-300"
                >
                  {deleting === c.consult_id ? "deleting…" : "delete"}
                </button>
              </li>
              );
            })}
          </ul>
        )}
      </div>
    </div>
  );
}
