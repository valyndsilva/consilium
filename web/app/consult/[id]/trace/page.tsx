"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { fetchConsultSnapshot } from "@/lib/api";
import type { ConsultState } from "@/lib/types";

export default function TracePage() {
  const params = useParams<{ id: string }>();
  const [state, setState] = useState<ConsultState | null>(null);

  useEffect(() => {
    fetchConsultSnapshot(params.id).then(setState);
  }, [params.id]);

  if (!state) {
    return (
      <div className="flex min-h-full items-center justify-center text-sm text-neutral-500 dark:text-neutral-400">
        loading trace…
      </div>
    );
  }

  const concurrent = state.timing.find((t) => t.node === "advocates_fanout_concurrent");
  const sequential = state.timing.find((t) => t.node === "advocates_fanout_sequential_equivalent");
  const totalCost = state.cost_ledger.reduce((sum, c) => sum + c.cost_usd, 0);

  return (
    <div className="min-h-full bg-neutral-50 px-8 py-10 font-sans text-neutral-900 dark:bg-neutral-950 dark:text-neutral-100">
      <div className="mx-auto flex max-w-4xl flex-col gap-8">
        <header>
          <a href={`/consult/${params.id}`} className="text-xs underline">← back to consultation</a>
          <h1 className="mt-2 text-lg font-medium">trace — {state.consult_id}</h1>
        </header>

        {concurrent && sequential && (
          <section>
            <h2 className="mb-2 text-sm text-neutral-500 dark:text-neutral-400">
              advocate fan-out: concurrent vs sequential
            </h2>
            <p className="font-mono text-sm tabular-nums">
              {concurrent.duration_ms?.toFixed(1)}ms concurrent vs {sequential.duration_ms?.toFixed(1)}ms
              sequential-equivalent ({((sequential.duration_ms ?? 1) / (concurrent.duration_ms ?? 1)).toFixed(1)}x)
            </p>
          </section>
        )}

        <section>
          <h2 className="mb-2 text-sm text-neutral-500 dark:text-neutral-400">
            per-node timing
          </h2>
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="border-b border-neutral-300 text-left text-neutral-500 dark:border-neutral-700 dark:text-neutral-400">
                <th className="py-1 pr-4 font-normal">node</th>
                <th className="py-1 text-right font-normal">duration</th>
              </tr>
            </thead>
            <tbody>
              {state.timing.map((t, i) => (
                <tr key={i} className="border-b border-neutral-200 dark:border-neutral-800">
                  <td className="py-1 pr-4">{t.node}</td>
                  <td className="py-1 text-right font-mono tabular-nums">{t.duration_ms?.toFixed(1)}ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <section>
          <h2 className="mb-2 text-sm text-neutral-500 dark:text-neutral-400">
            cost — ${totalCost.toFixed(4)} total
          </h2>
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="border-b border-neutral-300 text-left text-neutral-500 dark:border-neutral-700 dark:text-neutral-400">
                <th className="py-1 pr-4 font-normal">node</th>
                <th className="py-1 pr-4 text-right font-normal">prompt tokens</th>
                <th className="py-1 pr-4 text-right font-normal">completion tokens</th>
                <th className="py-1 text-right font-normal">cost</th>
              </tr>
            </thead>
            <tbody>
              {state.cost_ledger.map((c, i) => (
                <tr key={i} className="border-b border-neutral-200 dark:border-neutral-800">
                  <td className="py-1 pr-4">{c.node}</td>
                  <td className="py-1 pr-4 text-right font-mono tabular-nums">{c.prompt_tokens}</td>
                  <td className="py-1 pr-4 text-right font-mono tabular-nums">{c.completion_tokens}</td>
                  <td className="py-1 text-right font-mono tabular-nums">${c.cost_usd.toFixed(5)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <section>
          <h2 className="mb-2 text-sm text-neutral-500 dark:text-neutral-400">
            audit log — every check that ran
          </h2>
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="border-b border-neutral-300 text-left text-neutral-500 dark:border-neutral-700 dark:text-neutral-400">
                <th className="py-1 pr-4 font-normal">rule</th>
                <th className="py-1 pr-4 text-right font-normal">findings</th>
                <th className="py-1 text-right font-normal">duration</th>
              </tr>
            </thead>
            <tbody>
              {state.audit_log.map((run, i) => (
                <tr key={i} className="border-b border-neutral-200 dark:border-neutral-800">
                  <td className="py-1 pr-4">{run.rule_id}</td>
                  <td className="py-1 pr-4 text-right font-mono tabular-nums">{run.findings_raised}</td>
                  <td className="py-1 text-right font-mono tabular-nums">{run.duration_ms.toFixed(3)}ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        {state.proposals.length > 1 && (
          <section>
            <h2 className="mb-2 text-sm text-neutral-500 dark:text-neutral-400">
              revision passes ({state.proposals.length})
            </h2>
            {state.proposals.map((p, i) => (
              <div key={p.id} className="mb-2 text-xs">
                <p className="font-mono">pass {i + 1}: {p.id}</p>
                <p className="text-neutral-500 dark:text-neutral-400">{p.changes.length} changes proposed</p>
              </div>
            ))}
          </section>
        )}

        <section>
          <h2 className="mb-2 text-sm text-neutral-500 dark:text-neutral-400">raw state</h2>
          <pre className="max-h-96 overflow-auto border border-neutral-200 p-3 text-xs dark:border-neutral-800">
            {JSON.stringify(state, null, 2)}
          </pre>
        </section>
      </div>
    </div>
  );
}
