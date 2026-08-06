"use client";

import { useEffect, useState } from "react";
import { RegimenTable } from "@/components/RegimenTable";
import { RegimenDiff } from "@/components/RegimenDiff";
import { sampleRegimen } from "@/lib/sample-regimen";
import { afterRegimen, sampleChanges } from "@/lib/sample-diff";
import { mockConsultStream } from "@/lib/mock-stream";
import type { NodeEventEnvelope } from "@/lib/types";

export default function Home() {
  const [events, setEvents] = useState<NodeEventEnvelope[]>([]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      for await (const event of mockConsultStream()) {
        if (cancelled) return;
        setEvents((prev) => [...prev, event]);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="min-h-full bg-neutral-50 px-8 py-10 font-sans text-neutral-900 dark:bg-neutral-950 dark:text-neutral-100">
      <div className="mx-auto flex max-w-3xl flex-col gap-10">
        <header>
          <p className="text-xs tracking-wide text-neutral-500 dark:text-neutral-400">
            synthetic patient. no real patient data.
          </p>
          <h1 className="mt-1 text-lg font-medium">consilium — skeleton</h1>
        </header>

        <section>
          <h2 className="mb-3 text-sm text-neutral-500 dark:text-neutral-400">
            regimen
          </h2>
          <RegimenTable regimen={sampleRegimen} />
        </section>

        <section>
          <h2 className="mb-3 text-sm text-neutral-500 dark:text-neutral-400">
            regimen diff
          </h2>
          <RegimenDiff regimen={sampleRegimen} changes={sampleChanges} />
          <p className="mt-2 text-xs text-neutral-500 dark:text-neutral-400">
            {afterRegimen.length} of {sampleRegimen.length} medications remain
          </p>
        </section>

        <section>
          <h2 className="mb-3 text-sm text-neutral-500 dark:text-neutral-400">
            node events (mock stream)
          </h2>
          <ul className="flex flex-col gap-1 font-mono text-xs">
            {events.map((event) => (
              <li key={event.seq} className="border-b border-neutral-200 py-1 dark:border-neutral-800">
                {JSON.stringify(event)}
              </li>
            ))}
            {events.length === 0 && (
              <li className="text-neutral-500 dark:text-neutral-400">waiting for events…</li>
            )}
          </ul>
        </section>
      </div>
    </div>
  );
}
