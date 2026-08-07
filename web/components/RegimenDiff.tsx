import type { DrugEntry, RegimenChange } from "@/lib/types";
import { BADGE_BASE, CARD } from "@/lib/ui";

function changeFor(drugId: string, changes: RegimenChange[]): RegimenChange | undefined {
  return changes.find((c) => c.drug_ref === drugId);
}

const ACTION_BADGE: Record<RegimenChange["action"], string> = {
  stop: "border-red-200 bg-red-50 text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300",
  reduce:
    "border-amber-200 bg-amber-50 text-amber-700 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-300",
  substitute:
    "border-blue-200 bg-blue-50 text-blue-700 dark:border-blue-900 dark:bg-blue-950/40 dark:text-blue-300",
  monitor:
    "border-neutral-200 bg-neutral-100 text-neutral-600 dark:border-neutral-700 dark:bg-neutral-800 dark:text-neutral-300",
};

export function RegimenDiff({
  regimen,
  changes,
}: {
  regimen: DrugEntry[];
  changes: RegimenChange[];
}) {
  return (
    <div className={`${CARD} overflow-x-auto p-4`}>
      <table className="w-full min-w-140 border-collapse text-sm">
        <thead>
          <tr className="border-b border-neutral-200 text-left text-neutral-500 dark:border-neutral-800 dark:text-neutral-400">
            <th className="w-36 py-2 pr-4 font-normal">substance</th>
            <th className="w-28 py-2 pr-4 text-right font-normal">dose</th>
            <th className="py-2 font-normal">change</th>
          </tr>
        </thead>
        <tbody>
          {regimen.map((drug) => {
            const change = changeFor(drug.id, changes);
            const stopped = change?.action === "stop";
            return (
              <tr
                key={drug.id}
                className="border-b border-neutral-100 last:border-0 dark:border-neutral-800/60"
              >
                <td
                  className={`py-2.5 pr-4 ${stopped ? "text-neutral-400 line-through" : ""}`}
                >
                  {drug.substance}
                </td>
                <td className="py-2.5 pr-4 text-right font-mono tabular-nums">
                  {stopped ? (
                    <span className="text-neutral-400 line-through">
                      {drug.dose}
                      {drug.unit}
                    </span>
                  ) : change?.action === "reduce" ? (
                    <div className="flex flex-col items-end leading-tight">
                      <span className="text-xs text-neutral-400 line-through">
                        {drug.dose}
                        {drug.unit}
                      </span>
                      <span>{change.to}</span>
                    </div>
                  ) : (
                    <span>
                      {drug.dose}
                      {drug.unit}
                    </span>
                  )}
                </td>
                <td className="py-2.5 text-neutral-600 dark:text-neutral-400">
                  {change && (
                    <div className="flex items-start gap-2">
                      <span className={`${BADGE_BASE} shrink-0 ${ACTION_BADGE[change.action]}`}>
                        {change.action}
                      </span>
                      <span>{change.reason}</span>
                    </div>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
