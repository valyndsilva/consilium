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

  useEffect(() => {
    const timer = setInterval(() => setElapsed(Date.now() - startedAt), 1000);
    return () => clearInterval(timer);
  }, [startedAt]);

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
      <div className="flex min-h-full items-center justify-center text-sm text-neutral-500 dark:text-neutral-400">
        loading consult…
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
    <div className="min-h-full bg-neutral-50 px-8 py-6 font-sans text-neutral-900 dark:bg-neutral-950 dark:text-neutral-100">
      <div className="mx-auto flex max-w-6xl flex-col gap-6">
        <header className="flex items-center justify-between border-b border-neutral-200 pb-3 text-xs text-neutral-500 dark:border-neutral-800 dark:text-neutral-400">
          <span className="font-mono">{state.consult_id}</span>
          <div className="flex gap-4">
            <span>{Math.floor(elapsed / 1000)}s elapsed</span>
            <span className="font-mono tabular-nums">${cost.toFixed(4)}</span>
            <span>{state.status}</span>
            <a href={`/consult/${params.id}/trace`} className="underline">trace</a>
          </div>
        </header>

        <div className="grid grid-cols-[240px_1fr_320px] gap-6">
          <aside>
            <h2 className="mb-3 text-sm text-neutral-500 dark:text-neutral-400">specialists</h2>
            <SpecialtyPanel specialties={state.specialties} positions={state.positions} status={state.status} />
          </aside>

          <main>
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
          </main>

          <aside>
            <h2 className="mb-3 text-sm text-neutral-500 dark:text-neutral-400">findings</h2>
            <FindingsPanel findings={state.findings} />
            <Ledger ledger={state.ledger} />
          </aside>
        </div>

        {state.report && (
          <section className="border-t border-neutral-200 pt-4 text-sm dark:border-neutral-800">
            <h2 className="mb-2 text-sm text-neutral-500 dark:text-neutral-400">report</h2>
            <p className="whitespace-pre-wrap">{state.report}</p>
          </section>
        )}
      </div>

      {state.status === "awaiting_signoff" && latestProposal && (
        <SignoffModal proposal={latestProposal} ledger={state.ledger} onDecide={handleSignoff} />
      )}
    </div>
  );
}
