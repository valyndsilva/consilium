import type { DrugEntry } from "@/lib/types";
import { CARD } from "@/lib/ui";

const SPECIALTY_TINTS: Record<string, string> = {
  cardiology: "#8fb3c9", endocrinology: "#b3a17e", psychiatry: "#a98fc9",
  rheumatology: "#8fc9a1", neurology: "#c98f9d", urology: "#c9b28f",
  gastroenterology: "#8fc9c0", "pain-management": "#c98fae",
};

function specialtyTint(specialty: string): string {
  return SPECIALTY_TINTS[specialty] ?? "#a3a3a3";
}

export function RegimenTable({ regimen }: { regimen: DrugEntry[] }) {
  return (
    <div className={`${CARD} overflow-x-auto p-4`}>
      <table className="w-full min-w-140 border-collapse text-sm">
        <thead>
          <tr className="border-b border-neutral-200 text-left text-neutral-500 dark:border-neutral-800 dark:text-neutral-400">
            <th className="w-1 py-2 pr-2" aria-hidden />
            <th className="py-2 pr-4 font-normal">substance</th>
            <th className="py-2 pr-4 text-right font-normal">dose</th>
            <th className="py-2 pr-4 font-normal">frequency</th>
            <th className="py-2 pr-4 font-normal">route</th>
            <th className="py-2 pr-4 font-normal">started</th>
            <th className="py-2 font-normal">prescriber specialty</th>
          </tr>
        </thead>
        <tbody>
          {regimen.map((drug) => (
            <tr
              key={drug.id}
              className="border-b border-neutral-100 last:border-0 dark:border-neutral-800/60"
            >
              <td className="w-1 py-2.5 pr-2">
                <span
                  aria-hidden
                  className="block h-4 w-1 rounded-full"
                  style={{ backgroundColor: specialtyTint(drug.prescriber_specialty) }}
                />
              </td>
              <td className="py-2.5 pr-4">{drug.substance}</td>
              <td className="py-2.5 pr-4 text-right font-mono tabular-nums">
                {drug.dose}
                {drug.unit}
              </td>
              <td className="py-2.5 pr-4">{drug.frequency}</td>
              <td className="py-2.5 pr-4">{drug.route}</td>
              <td className="py-2.5 pr-4 font-mono tabular-nums">{drug.started}</td>
              <td className="py-2.5">{drug.prescriber_specialty}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
