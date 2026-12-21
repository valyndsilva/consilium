"use client";

import { useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { RegimenTable } from "@/components/RegimenTable";
import { RegimenDiff } from "@/components/RegimenDiff";
import { SpecialtyPanel } from "@/components/SpecialtyPanel";
import { FindingsPanel } from "@/components/FindingsPanel";
import { Ledger } from "@/components/Ledger";
import { SignoffModal } from "@/components/SignoffModal";
import { ConsultUnavailable } from "@/components/ConsultUnavailable";
import { fetchConsultSnapshot, streamConsult, mergeConsultState, approveConsult, revertConsult } from "@/lib/api";
import type { ConsultState } from "@/lib/types";
import { BADGE_BASE, CARD, formatStatus, STATUS_BADGE } from "@/lib/ui";

export default function ConsultPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const [state, setState] = useState<ConsultState | null>(null);
  const [startedAt] = useState(() => Date.now());
  const [elapsed, setElapsed] = useState(0);
  const [dismissedProposalId, setDismissedProposalId] = useState<string | null>(null);
  const [reverting, setReverting] = useState(false);
  const [unavailable, setUnavailable] = useState(false);
  const stateRef = useRef<ConsultState | null>(null);

  const active = state ? ["created", "running"].includes(state.status) : true;

  useEffect(() => {
    if (!active) return;
    const timer = setInterval(() => setElapsed(Date.now() - startedAt), 1000);
    return () => clearInterval(timer);
  }, [startedAt, active]);

  async function watchStream(cancelledRef: { current: boolean }) {
    await streamConsult(params.id, (event) => {
      if (cancelledRef.current) return;
      if (event.event === "node_update" && stateRef.current) {
        const merged = mergeConsultState(stateRef.current, event.data as Partial<ConsultState>);
        stateRef.current = merged;
        setState(merged);
      }
      if (event.event === "snapshot") {
        stateRef.current = event.data as ConsultState;
        setState(event.data as ConsultState);
      }
    });
  }

  useEffect(() => {
    const cancelledRef = { current: false };
    (async () => {
      const snapshot = await fetchConsultSnapshot(params.id);
      if (cancelledRef.current || !snapshot) return;
      setState(snapshot);
      stateRef.current = snapshot;
      await watchStream(cancelledRef);
    })().catch(() => {
      if (!cancelledRef.current && !stateRef.current) setUnavailable(true);
    });
    return () => {
      cancelledRef.current = true;
    };
  }, [params.id]);

  async function handleSignoff(approved: boolean, annotation: string | null) {
    setDismissedProposalId(null);
    await approveConsult(params.id, approved, annotation);
    router.refresh();
    // A rejection with revision budget left resumes into a real mediate
    // pass rather than finishing instantly: reconnect to the live stream
    // so the clinician sees it happen instead of a frozen modal.
    await watchStream({ current: false });
  }

  async function handleRevert() {
    if (!confirm("undo this decision and go back to the sign-off gate?")) return;
    setReverting(true);
    try {
      await revertConsult(params.id);
      const snapshot = await fetchConsultSnapshot(params.id);
      stateRef.current = snapshot;
      setState(snapshot);
    } finally {
      setReverting(false);
    }
  }

  if (unavailable) return <ConsultUnavailable />;

  if (!state) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-neutral-50 font-sans dark:bg-neutral-950">
        <p className="text-2xl font-semibold tracking-tight text-neutral-950 dark:text-neutral-50">
          consilium
        </p>
        <div className="flex items-center gap-2">
          <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-neutral-900 [animation-delay:-0.3s] dark:bg-neutral-100" />
          <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-neutral-900 [animation-delay:-0.15s] dark:bg-neutral-100" />
          <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-neutral-900 dark:bg-neutral-100" />
        </div>
        <p className="text-sm text-neutral-500 dark:text-neutral-400">gathering the specialists</p>
        <p className="font-mono text-xs text-neutral-400 dark:text-neutral-600">{params.id}</p>
      </div>
    );
  }

  const cost = state.cost_ledger.reduce((sum, c) => sum + c.cost_usd, 0);
  const latestProposal = state.proposals.at(-1);
  const afterRegimen = latestProposal
    ? state.regimen.filter(
        (d) => !latestProposal.changes.some((c) => c.drug_ref === d.id && c.action === "stop"),
      )
    : state.regimen;

  return (
    <div className="min-h-full bg-neutral-50 font-sans text-neutral-900 dark:bg-neutral-950 dark:text-neutral-100">
      <nav className="border-b border-neutral-200 bg-white dark:border-neutral-800 dark:bg-neutral-900/50">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-8 py-4">
          <a
            href="/"
            className="flex items-center gap-2 text-lg font-semibold tracking-tight text-neutral-950 no-underline hover:text-neutral-600 dark:text-neutral-50 dark:hover:text-neutral-300"
          >
            <span aria-hidden>←</span> consilium
          </a>
          <div className="flex items-center gap-5 text-xs text-neutral-500 dark:text-neutral-400">
            <span className="font-mono">{state.consult_id}</span>
            {active && <span>{Math.floor(elapsed / 1000)}s elapsed</span>}
            <span className="font-mono tabular-nums">${cost.toFixed(4)}</span>
            <span className={`${BADGE_BASE} ${STATUS_BADGE[state.status] ?? STATUS_BADGE.created}`}>
              {formatStatus(state.status)}
            </span>
            <a href={`/consult/${params.id}/trace`} className="underline">trace</a>
            <a href="/consults" className="underline">history</a>
          </div>
        </div>
      </nav>

      <div className="mx-auto flex max-w-6xl flex-col gap-6 px-8 py-8">

        {state.status === "awaiting_signoff" && latestProposal && dismissedProposalId === latestProposal.id && (
          <button
            type="button"
            onClick={() => setDismissedProposalId(null)}
            className="flex items-center justify-between rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-left text-sm text-amber-900 transition-colors hover:bg-amber-100 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-300 dark:hover:bg-amber-950/60"
          >
            <span>sign-off pending — this consultation is waiting for your decision</span>
            <span className="font-medium underline">review →</span>
          </button>
        )}

        <div className="grid grid-cols-[260px_1fr] gap-6">
          <aside>
            <h2 className="mb-3 text-sm font-semibold text-neutral-700 dark:text-neutral-300">specialists</h2>
            <SpecialtyPanel specialties={state.specialties} positions={state.positions} status={state.status} />
          </aside>

          <main className="flex flex-col gap-8">
            {state.awaiting_signoff && state.awaiting_signoff.status !== "pending" && (
              <section
                className={`${CARD} border-l-4 p-5 ${
                  state.awaiting_signoff.status === "rejected"
                    ? "border-l-red-400 dark:border-l-red-600"
                    : "border-l-emerald-400 dark:border-l-emerald-600"
                }`}
              >
                <div className="flex items-center gap-2.5">
                  <span
                    aria-hidden
                    className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-base ${
                      state.awaiting_signoff.status === "rejected"
                        ? "bg-red-50 text-red-600 dark:bg-red-950/40 dark:text-red-400"
                        : "bg-emerald-50 text-emerald-600 dark:bg-emerald-950/40 dark:text-emerald-400"
                    }`}
                  >
                    {state.awaiting_signoff.status === "rejected" ? "✕" : "✓"}
                  </span>
                  <div>
                    <h2 className="text-sm font-semibold text-neutral-700 dark:text-neutral-300">
                      sign-off {state.awaiting_signoff.status}
                    </h2>
                    {state.awaiting_signoff.status === "rejected" && (
                      <p className="text-xs text-neutral-500 dark:text-neutral-400">
                        the proposed changes were not applied — the regimen is unchanged
                      </p>
                    )}
                  </div>
                </div>
                {state.awaiting_signoff.annotation && (
                  <p className="mt-3 whitespace-pre-wrap rounded-md border border-neutral-200 bg-neutral-50 px-3 py-2 text-sm text-neutral-700 dark:border-neutral-800 dark:bg-neutral-950/50 dark:text-neutral-300">
                    {state.awaiting_signoff.annotation}
                  </p>
                )}
                <button
                  type="button"
                  onClick={handleRevert}
                  disabled={reverting}
                  className="mt-3 text-xs font-medium text-neutral-500 underline decoration-dotted transition-colors hover:text-neutral-900 disabled:opacity-40 dark:text-neutral-400 dark:hover:text-neutral-100"
                >
                  {reverting ? "undoing…" : "wrong decision? undo and decide again"}
                </button>
              </section>
            )}

            {state.report && (
              <section className={`${CARD} p-5`}>
                <h2 className="mb-2 text-sm font-semibold text-neutral-700 dark:text-neutral-300">report</h2>
                <p className="whitespace-pre-wrap text-sm leading-relaxed">{state.report}</p>
              </section>
            )}

            <section>
              <h2 className="mb-3 text-sm font-semibold text-neutral-700 dark:text-neutral-300">
                {latestProposal ? "regimen diff" : "regimen"}
              </h2>
              {latestProposal ? (
                <>
                  <RegimenDiff regimen={state.regimen} changes={latestProposal.changes} />
                  <p className="mt-2 text-xs text-neutral-500 dark:text-neutral-400">
                    {afterRegimen.length} of {state.regimen.length} medications remain
                  </p>
                </>
              ) : (
                <RegimenTable regimen={state.regimen} />
              )}
            </section>

            <section>
              <h2 className="mb-3 text-sm font-semibold text-neutral-700 dark:text-neutral-300">findings</h2>
              <FindingsPanel findings={state.findings} />
              <Ledger ledger={state.ledger} />
            </section>
          </main>
        </div>
      </div>

      {state.status === "awaiting_signoff" && latestProposal && dismissedProposalId !== latestProposal.id && (
        <SignoffModal
          proposal={latestProposal}
          ledger={state.ledger}
          onDecide={handleSignoff}
          onClose={() => setDismissedProposalId(latestProposal.id)}
        />
      )}
    </div>
  );
}
