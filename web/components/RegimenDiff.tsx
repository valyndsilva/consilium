import type { DrugEntry, RegimenChange } from "@/lib/types";

function changeFor(drugId: string, changes: RegimenChange[]): RegimenChange | undefined {
  return changes.find((c) => c.drug_ref === drugId);
}

export function RegimenDiff({
  regimen,
  changes,
}: {
  regimen: DrugEntry[];
  changes: RegimenChange[];
}) {
  return (
    <table className="w-full border-collapse text-sm">
      <thead>
        <tr className="border-b border-neutral-300 text-left text-neutral-500 dark:border-neutral-700 dark:text-neutral-400">
          <th className="py-2 pr-4 font-normal">substance</th>
          <th className="py-2 pr-4 text-right font-normal">dose</th>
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
              className="border-b border-neutral-200 dark:border-neutral-800"
            >
              <td
                className={`py-2 pr-4 ${stopped ? "text-neutral-400 line-through" : ""}`}
              >
                {drug.substance}
              </td>
              <td className="py-2 pr-4 text-right font-mono tabular-nums">
                {stopped ? (
                  <span className="text-neutral-400 line-through">
                    {drug.dose}
                    {drug.unit}
                  </span>
                ) : change?.action === "reduce" ? (
                  <span>
                    {change.from} → {change.to}
                  </span>
                ) : (
                  <span>
                    {drug.dose}
                    {drug.unit}
                  </span>
                )}
              </td>
              <td className="py-2 text-neutral-600 dark:text-neutral-400">
                {change ? change.reason : ""}
              </td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}
