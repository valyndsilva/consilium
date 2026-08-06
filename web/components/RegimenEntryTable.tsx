"use client";

import type { DrugEntry } from "@/lib/types";
import { SPECIALTIES, SUBSTANCE_PALETTE } from "@/lib/palette";

let nextRowId = 1;

function emptyDrug(): DrugEntry {
  return {
    id: `entry-${nextRowId++}`,
    substance: "",
    dose: 0,
    unit: "mg",
    frequency: "once daily",
    route: "oral",
    started: new Date().toISOString().slice(0, 10),
    prescriber_specialty: SPECIALTIES[0],
    indication_ref: null,
  };
}

export function RegimenEntryTable({
  regimen,
  onChange,
}: {
  regimen: DrugEntry[];
  onChange: (regimen: DrugEntry[]) => void;
}) {
  function updateRow(index: number, patch: Partial<DrugEntry>) {
    const next = regimen.slice();
    next[index] = { ...next[index], ...patch };
    onChange(next);
  }

  function removeRow(index: number) {
    onChange(regimen.filter((_, i) => i !== index));
  }

  function addRow() {
    onChange([...regimen, emptyDrug()]);
  }

  return (
    <div className="flex flex-col gap-2">
      <table className="w-full border-collapse text-sm">
        <thead>
          <tr className="border-b border-neutral-300 text-left text-neutral-500 dark:border-neutral-700 dark:text-neutral-400">
            <th className="py-2 pr-2 font-normal">substance</th>
            <th className="py-2 pr-2 text-right font-normal">dose</th>
            <th className="py-2 pr-2 font-normal">unit</th>
            <th className="py-2 pr-2 font-normal">frequency</th>
            <th className="py-2 pr-2 font-normal">route</th>
            <th className="py-2 pr-2 font-normal">started</th>
            <th className="py-2 pr-2 font-normal">specialty</th>
            <th className="py-2 font-normal" aria-hidden />
          </tr>
        </thead>
        <tbody>
          {regimen.map((drug, index) => (
            <tr key={drug.id} className="border-b border-neutral-200 dark:border-neutral-800">
              <td className="py-1 pr-2">
                <input
                  list="substance-palette"
                  value={drug.substance}
                  onChange={(e) => updateRow(index, { substance: e.target.value })}
                  className="w-32 border border-neutral-300 bg-transparent px-1 py-0.5 dark:border-neutral-700"
                />
              </td>
              <td className="py-1 pr-2 text-right">
                <input
                  type="number"
                  value={drug.dose}
                  onChange={(e) => updateRow(index, { dose: Number(e.target.value) })}
                  className="w-16 border border-neutral-300 bg-transparent px-1 py-0.5 text-right font-mono tabular-nums dark:border-neutral-700"
                />
              </td>
              <td className="py-1 pr-2">
                <input
                  value={drug.unit}
                  onChange={(e) => updateRow(index, { unit: e.target.value })}
                  className="w-14 border border-neutral-300 bg-transparent px-1 py-0.5 dark:border-neutral-700"
                />
              </td>
              <td className="py-1 pr-2">
                <input
                  value={drug.frequency}
                  onChange={(e) => updateRow(index, { frequency: e.target.value })}
                  className="w-28 border border-neutral-300 bg-transparent px-1 py-0.5 dark:border-neutral-700"
                />
              </td>
              <td className="py-1 pr-2">
                <input
                  value={drug.route}
                  onChange={(e) => updateRow(index, { route: e.target.value })}
                  className="w-16 border border-neutral-300 bg-transparent px-1 py-0.5 dark:border-neutral-700"
                />
              </td>
              <td className="py-1 pr-2">
                <input
                  type="date"
                  value={drug.started}
                  onChange={(e) => updateRow(index, { started: e.target.value })}
                  className="border border-neutral-300 bg-transparent px-1 py-0.5 font-mono text-xs tabular-nums dark:border-neutral-700"
                />
              </td>
              <td className="py-1 pr-2">
                <select
                  value={drug.prescriber_specialty}
                  onChange={(e) => updateRow(index, { prescriber_specialty: e.target.value })}
                  className="border border-neutral-300 bg-transparent px-1 py-0.5 dark:border-neutral-700"
                >
                  {SPECIALTIES.map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </td>
              <td className="py-1">
                <button
                  type="button"
                  onClick={() => removeRow(index)}
                  aria-label={`remove ${drug.substance || "row"}`}
                  className="px-2 text-neutral-500 hover:text-neutral-900 dark:hover:text-neutral-100"
                >
                  ×
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <datalist id="substance-palette">
        {SUBSTANCE_PALETTE.map((s) => (
          <option key={s} value={s} />
        ))}
      </datalist>
      <button
        type="button"
        onClick={addRow}
        className="self-start border border-neutral-300 px-3 py-1 text-sm hover:bg-neutral-100 dark:border-neutral-700 dark:hover:bg-neutral-900"
      >
        + add medication
      </button>
    </div>
  );
}
