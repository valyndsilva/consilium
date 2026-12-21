"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { fetchConsultSnapshot } from "@/lib/api";
import { ConsultUnavailable } from "@/components/ConsultUnavailable";
import type { ConsultState } from "@/lib/types";
import { CARD } from "@/lib/ui";

export default function TracePage() {
  const params = useParams<{ id: string }>();
  const [state, setState] = useState<ConsultState | null>(null);
  const [unavailable, setUnavailable] = useState(false);

  useEffect(() => {
    fetchConsultSnapshot(params.id).then(setState).catch(() => setUnavailable(true));
  }, [params.id]);

  if (unavailable) return <ConsultUnavailable />;

  if (!state) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-neutral-50 text-sm text-neutral-500 dark:bg-neutral-950 dark:text-neutral-400">
        loading trace…
      </div>
    );
  }

  const concurrent = state.timing.find((t) => t.node === "advocates_fanout_concurrent");
  const sequential = state.timing.find((t) => t.node === "advocates_fanout_sequential_equivalent");
  const totalCost = state.cost_ledger.reduce((sum, c) => sum + c.cost_usd, 0);
  const speedup = concurrent && sequential && concurrent.duration_ms
    ? (sequential.duration_ms ?? 1) / concurrent.duration_ms
    : null;

  return (
    <div className="min-h-full bg-neutral-50 font-sans text-neutral-900 dark:bg-neutral-950 dark:text-neutral-100">
      <nav className="border-b border-neutral-200 bg-white dark:border-neutral-800 dark:bg-neutral-900/50">
        <div className="mx-auto flex max-w-4xl items-center justify-between px-8 py-4">
          <a
            href={`/consult/${params.id}`}
            className="flex items-center gap-2 text-sm font-medium text-neutral-700 no-underline hover:text-neutral-950 dark:text-neutral-300 dark:hover:text-neutral-50"
          >
            <span aria-hidden>←</span> back to consultation
          </a>
          <span className="font-mono text-xs text-neutral-500 dark:text-neutral-400">{state.consult_id}</span>
        </div>
      </nav>

      <div className="mx-auto flex max-w-4xl flex-col gap-6 px-8 py-8">
        <h1 className="text-xl font-semibold">trace</h1>

        {concurrent && sequential && (
          <section className={`${CARD} p-5`}>
            <h2 className="mb-3 text-sm font-semibold text-neutral-700 dark:text-neutral-300">
              advocate fan-out
            </h2>
            <div className="flex flex-wrap items-baseline gap-x-8 gap-y-2">
              <div>
                <p className="font-mono text-2xl font-semibold tabular-nums">
                  {concurrent.duration_ms?.toFixed(0)}ms
                </p>
                <p className="text-xs text-neutral-500 dark:text-neutral-400">concurrent</p>
              </div>
              <div>
                <p className="font-mono text-2xl font-semibold tabular-nums text-neutral-400 dark:text-neutral-600">
                  {sequential.duration_ms?.toFixed(0)}ms
                </p>
                <p className="text-xs text-neutral-500 dark:text-neutral-400">sequential-equivalent</p>
              </div>
              {speedup && (
                <div>
                  <p className="font-mono text-2xl font-semibold tabular-nums text-emerald-600 dark:text-emerald-400">
                    {speedup.toFixed(1)}x
                  </p>
                  <p className="text-xs text-neutral-500 dark:text-neutral-400">speed-up</p>
                </div>
              )}
            </div>
          </section>
        )}

        <section className={`${CARD} overflow-x-auto p-5`}>
          <h2 className="mb-3 text-sm font-semibold text-neutral-700 dark:text-neutral-300">
            per-node timing
          </h2>
          <table className="w-full min-w-100 border-collapse text-sm">
            <thead>
              <tr className="border-b border-neutral-200 text-left text-neutral-500 dark:border-neutral-800 dark:text-neutral-400">
                <th className="py-1.5 pr-4 font-normal">node</th>
                <th className="py-1.5 text-right font-normal">duration</th>
              </tr>
            </thead>
            <tbody>
              {state.timing.map((t, i) => (
                <tr key={i} className="border-b border-neutral-100 last:border-0 dark:border-neutral-800/60">
                  <td className="py-1.5 pr-4">{t.node}</td>
                  <td className="py-1.5 text-right font-mono tabular-nums">{t.duration_ms?.toFixed(1)}ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <section className={`${CARD} overflow-x-auto p-5`}>
          <h2 className="mb-3 text-sm font-semibold text-neutral-700 dark:text-neutral-300">
            cost — <span className="font-mono tabular-nums">${totalCost.toFixed(4)}</span> total
          </h2>
          <table className="w-full min-w-100 border-collapse text-sm">
            <thead>
              <tr className="border-b border-neutral-200 text-left text-neutral-500 dark:border-neutral-800 dark:text-neutral-400">
                <th className="py-1.5 pr-4 font-normal">node</th>
                <th className="py-1.5 pr-4 text-right font-normal">prompt tokens</th>
                <th className="py-1.5 pr-4 text-right font-normal">completion tokens</th>
                <th className="py-1.5 text-right font-normal">cost</th>
              </tr>
            </thead>
            <tbody>
              {state.cost_ledger.map((c, i) => (
                <tr key={i} className="border-b border-neutral-100 last:border-0 dark:border-neutral-800/60">
                  <td className="py-1.5 pr-4">{c.node}</td>
                  <td className="py-1.5 pr-4 text-right font-mono tabular-nums">{c.prompt_tokens}</td>
                  <td className="py-1.5 pr-4 text-right font-mono tabular-nums">{c.completion_tokens}</td>
                  <td className="py-1.5 text-right font-mono tabular-nums">${c.cost_usd.toFixed(5)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <section className={`${CARD} overflow-x-auto p-5`}>
          <h2 className="mb-3 text-sm font-semibold text-neutral-700 dark:text-neutral-300">
            audit log — every check that ran
          </h2>
          <table className="w-full min-w-100 border-collapse text-sm">
            <thead>
              <tr className="border-b border-neutral-200 text-left text-neutral-500 dark:border-neutral-800 dark:text-neutral-400">
                <th className="py-1.5 pr-4 font-normal">rule</th>
                <th className="py-1.5 pr-4 text-right font-normal">findings</th>
                <th className="py-1.5 text-right font-normal">duration</th>
              </tr>
            </thead>
            <tbody>
              {state.audit_log.map((run, i) => (
                <tr key={i} className="border-b border-neutral-100 last:border-0 dark:border-neutral-800/60">
                  <td className="py-1.5 pr-4">{run.rule_id}</td>
                  <td className="py-1.5 pr-4 text-right font-mono tabular-nums">{run.findings_raised}</td>
                  <td className="py-1.5 text-right font-mono tabular-nums">{run.duration_ms.toFixed(3)}ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        {state.proposals.length > 1 && (
          <section className={`${CARD} p-5`}>
            <h2 className="mb-3 text-sm font-semibold text-neutral-700 dark:text-neutral-300">
              revision passes ({state.proposals.length})
            </h2>
            <div className="flex flex-col gap-2">
              {state.proposals.map((p, i) => (
                <div key={p.id} className="rounded-md border border-neutral-200 p-2.5 text-xs dark:border-neutral-800">
                  <p className="font-mono">pass {i + 1}: {p.id}</p>
                  <p className="mt-0.5 text-neutral-500 dark:text-neutral-400">{p.changes.length} changes proposed</p>
                </div>
              ))}
            </div>
          </section>
        )}

        <section className={`${CARD} p-5`}>
          <h2 className="mb-3 text-sm font-semibold text-neutral-700 dark:text-neutral-300">raw state</h2>
          <pre className="max-h-96 overflow-auto rounded-md border border-neutral-200 bg-neutral-50 p-3 text-xs dark:border-neutral-800 dark:bg-neutral-950">
            {JSON.stringify(state, null, 2)}
          </pre>
        </section>
      </div>
    </div>
  );
}
