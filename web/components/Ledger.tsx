import type { TradeOff } from "@/lib/types";

export function Ledger({ ledger }: { ledger: TradeOff[] }) {
  if (ledger.length === 0) {
    return null;
  }
  return (
    <div className="mt-6">
      <h3 className="mb-2 text-xs uppercase tracking-wide text-neutral-500 dark:text-neutral-400">
        trade-off ledger
      </h3>
      <ul className="flex flex-col gap-2">
        {ledger.map((entry) => (
          <li key={entry.change_ref} className="border-l-2 border-neutral-300 pl-2 text-sm dark:border-neutral-700">
            <p>{entry.rationale}</p>
            <p className="mt-0.5 text-xs text-neutral-500 dark:text-neutral-400">
              overrides {entry.overrides.join(", ")}
            </p>
          </li>
        ))}
      </ul>
    </div>
  );
}
