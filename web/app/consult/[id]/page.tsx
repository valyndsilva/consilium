"use client";

import { useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { RegimenTable } from "@/components/RegimenTable";
import { RegimenDiff } from "@/components/RegimenDiff";
import { SpecialtyPanel } from "@/components/SpecialtyPanel";
import { FindingsPanel } from "@/components/FindingsPanel";
import { Ledger } from "@/components/Ledger";
import { SignoffModal } from "@/components/SignoffModal";
import { fetchConsultSnapshot, streamConsult, mergeConsultState, approveConsult } from "@/lib/api";
import type { ConsultState } from "@/lib/types";

export default function ConsultPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const [state, setState] = useState<ConsultState | null>(null);
  const [startedAt] = useState(() => Date.now());
  const [elapsed, setElapsed] = useState(0);
  const stateRef = useRef<ConsultState | null>(null);

  const active = state ? ["created", "running"].includes(state.status) : true;

  useEffect(() => {
    if (!active) return;
    const timer = setInterval(() => setElapsed(Date.now() - startedAt), 1000);
    return () => clearInterval(timer);
  }, [startedAt, active]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const snapshot = await fetchConsultSnapshot(params.id);
      if (cancelled || !snapshot) return;
      setState(snapshot);
      stateRef.current = snapshot;

      await streamConsult(params.id, (event) => {
        if (cancelled) return;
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
    })();
    return () => {
      cancelled = true;
    };
  }, [params.id]);

  async function handleSignoff(approved: boolean, annotation: string | null) {
    await approveConsult(params.id, approved, annotation);
    router.refresh();
    const snapshot = await fetchConsultSnapshot(params.id);
    setState(snapshot);
  }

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
            <span className="border border-neutral-300 px-1.5 py-0.5 text-neutral-700 dark:border-neutral-700 dark:text-neutral-300">
              {state.status}
            </span>
            <a href={`/consult/${params.id}/trace`} className="underline">trace</a>
          </div>
        </div>
      </nav>

      <div className="mx-auto flex max-w-6xl flex-col gap-6 px-8 py-6">

        <div className="grid grid-cols-[240px_1fr] gap-6">
          <aside>
            <h2 className="mb-3 text-sm text-neutral-500 dark:text-neutral-400">specialists</h2>
            <SpecialtyPanel specialties={state.specialties} positions={state.positions} status={state.status} />
          </aside>

          <main className="flex flex-col gap-8">
            {state.report && (
              <section className="border border-neutral-200 bg-white p-4 dark:border-neutral-800 dark:bg-neutral-900/50">
                <h2 className="mb-2 text-sm text-neutral-500 dark:text-neutral-400">report</h2>
                <p className="whitespace-pre-wrap text-sm">{state.report}</p>
                {state.awaiting_signoff && state.awaiting_signoff.status !== "pending" && (
                  <div className="mt-4 border-t border-neutral-200 pt-3 text-sm dark:border-neutral-800">
                    <p className="font-medium">{state.awaiting_signoff.status}</p>
                    {state.awaiting_signoff.annotation && (
                      <p className="mt-1 whitespace-pre-wrap text-neutral-600 dark:text-neutral-400">
                        {state.awaiting_signoff.annotation}
                      </p>
                    )}
                  </div>
                )}
              </section>
            )}

            <section>
              <h2 className="mb-3 text-sm text-neutral-500 dark:text-neutral-400">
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
              <h2 className="mb-3 text-sm text-neutral-500 dark:text-neutral-400">findings</h2>
              <FindingsPanel findings={state.findings} />
              <Ledger ledger={state.ledger} />
            </section>
          </main>
        </div>
      </div>

      {state.status === "awaiting_signoff" && latestProposal && (
        <SignoffModal proposal={latestProposal} ledger={state.ledger} onDecide={handleSignoff} />
      )}
    </div>
  );
}
