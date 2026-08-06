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

const FIELD =
  "rounded-sm border border-neutral-300 bg-white px-2 py-1.5 text-sm outline-none transition-colors focus:border-neutral-900 focus:ring-1 focus:ring-neutral-900 dark:border-neutral-700 dark:bg-neutral-950 dark:focus:border-neutral-100 dark:focus:ring-neutral-100";

const SELECT_FIELD =
  `${FIELD} appearance-none bg-size-[14px] bg-position-[right_0.5rem_center] bg-no-repeat pr-6 bg-[url('data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20viewBox%3D%220%200%2020%2020%22%20fill%3D%22%23737373%22%3E%3Cpath%20d%3D%22M5.5%207.5l4.5%205%204.5-5z%22%2F%3E%3C%2Fsvg%3E')]`;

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
    <div className="flex flex-col gap-3">
      <div className="overflow-x-auto">
        <table className="w-full min-w-220 border-collapse text-sm">
          <thead>
            <tr className="border-b border-neutral-300 text-left text-neutral-500 dark:border-neutral-700 dark:text-neutral-400">
              <th className="w-40 py-2 pr-2 font-normal">substance</th>
              <th className="w-20 py-2 pr-2 text-right font-normal">dose</th>
              <th className="w-16 py-2 pr-2 font-normal">unit</th>
              <th className="w-32 py-2 pr-2 font-normal">frequency</th>
              <th className="w-20 py-2 pr-2 font-normal">route</th>
              <th className="w-36 py-2 pr-2 font-normal">started</th>
              <th className="w-36 py-2 pr-2 font-normal">specialty</th>
              <th className="w-10 py-2 font-normal" aria-hidden />
            </tr>
          </thead>
          <tbody>
            {regimen.map((drug, index) => (
              <tr key={drug.id} className="border-b border-neutral-200 dark:border-neutral-800">
                <td className="py-1.5 pr-2">
                  <input
                    list="substance-palette"
                    autoComplete="off"
                    value={drug.substance}
                    onChange={(e) => updateRow(index, { substance: e.target.value })}
                    placeholder="e.g. amlodipine"
                    className={`w-full ${FIELD}`}
                  />
                </td>
                <td className="py-1.5 pr-2">
                  <input
                    type="number"
                    value={drug.dose}
                    onChange={(e) => updateRow(index, { dose: Number(e.target.value) })}
                    className={`w-full text-right font-mono tabular-nums ${FIELD}`}
                  />
                </td>
                <td className="py-1.5 pr-2">
                  <input
                    value={drug.unit}
                    onChange={(e) => updateRow(index, { unit: e.target.value })}
                    className={`w-full ${FIELD}`}
                  />
                </td>
                <td className="py-1.5 pr-2">
                  <input
                    value={drug.frequency}
                    onChange={(e) => updateRow(index, { frequency: e.target.value })}
                    className={`w-full ${FIELD}`}
                  />
                </td>
                <td className="py-1.5 pr-2">
                  <input
                    value={drug.route}
                    onChange={(e) => updateRow(index, { route: e.target.value })}
                    className={`w-full ${FIELD}`}
                  />
                </td>
                <td className="py-1.5 pr-2">
                  <input
                    type="date"
                    value={drug.started}
                    onChange={(e) => updateRow(index, { started: e.target.value })}
                    className={`w-full font-mono text-xs tabular-nums ${FIELD}`}
                  />
                </td>
                <td className="py-1.5 pr-2">
                  <select
                    value={drug.prescriber_specialty}
                    onChange={(e) => updateRow(index, { prescriber_specialty: e.target.value })}
                    className={`w-full ${SELECT_FIELD}`}
                  >
                    {SPECIALTIES.map((s) => (
                      <option key={s} value={s}>{s}</option>
                    ))}
                  </select>
                </td>
                <td className="py-1.5">
                  <button
                    type="button"
                    onClick={() => removeRow(index)}
                    aria-label={`remove ${drug.substance || "row"}`}
                    className="flex h-8 w-8 items-center justify-center rounded-sm border border-transparent text-neutral-400 transition-colors hover:border-neutral-300 hover:text-neutral-900 dark:hover:border-neutral-700 dark:hover:text-neutral-100"
                  >
                    ×
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <datalist id="substance-palette">
        {SUBSTANCE_PALETTE.map((s) => (
          <option key={s} value={s} />
        ))}
      </datalist>
      <button
        type="button"
        onClick={addRow}
        className="self-start rounded-sm border border-neutral-300 px-3 py-1.5 text-sm transition-colors hover:border-neutral-900 hover:bg-neutral-100 dark:border-neutral-700 dark:hover:border-neutral-100 dark:hover:bg-neutral-900"
      >
        + add medication
      </button>
    </div>
  );
}
