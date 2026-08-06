"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { RegimenTable } from "@/components/RegimenTable";
import { RegimenEntryTable } from "@/components/RegimenEntryTable";
import { FIXTURE_PATIENTS } from "@/lib/fixture-patients";
import { startConsult } from "@/lib/api";
import type { DrugEntry, Patient } from "@/lib/types";

function emptyPatient(): Patient {
  return {
    age: 75, sex: "female", weight_kg: 70,
    egfr: null, egfr_measured_at: null,
    conditions: [], events: [], labs: {},
  };
}

export default function Home() {
  const router = useRouter();
  const [mode, setMode] = useState<"fixture" | "custom">("fixture");
  const [fixtureId, setFixtureId] = useState(FIXTURE_PATIENTS[0].id);
  const [patient, setPatient] = useState<Patient>(emptyPatient());
  const [regimen, setRegimen] = useState<DrugEntry[]>([]);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const selectedFixture = FIXTURE_PATIENTS.find((f) => f.id === fixtureId)!;
  const activePatient = mode === "fixture" ? selectedFixture.patient : patient;
  const activeRegimen = mode === "fixture" ? selectedFixture.regimen : regimen;

  async function runConsultation() {
    setError(null);
    setStarting(true);
    try {
      const { consult_id } = await startConsult(activePatient, activeRegimen);
      router.push(`/consult/${consult_id}`);
    } catch {
      setError("could not start the consultation. is the API running?");
      setStarting(false);
    }
  }

  return (
    <div className="min-h-full bg-neutral-50 px-8 py-10 font-sans text-neutral-900 dark:bg-neutral-950 dark:text-neutral-100">
      <div className="mx-auto flex max-w-3xl flex-col gap-8">
        <header>
          <p className="border border-neutral-300 px-3 py-1.5 text-xs tracking-wide text-neutral-500 dark:border-neutral-700 dark:text-neutral-400">
            synthetic patient. no real patient data.
          </p>
          <h1 className="mt-3 text-lg font-medium">consilium</h1>
          <p className="text-sm text-neutral-500 dark:text-neutral-400">
            five specialists prescribed for one patient and never met. this is the meeting.
          </p>
        </header>

        <div className="flex gap-1 text-sm">
          <button
            onClick={() => setMode("fixture")}
            className={`border px-3 py-1.5 ${mode === "fixture" ? "border-neutral-900 dark:border-neutral-100" : "border-neutral-300 text-neutral-500 dark:border-neutral-700"}`}
          >
            use a fixture patient
          </button>
          <button
            onClick={() => setMode("custom")}
            className={`border px-3 py-1.5 ${mode === "custom" ? "border-neutral-900 dark:border-neutral-100" : "border-neutral-300 text-neutral-500 dark:border-neutral-700"}`}
          >
            enter your own regimen
          </button>
        </div>

        {mode === "fixture" && (
          <section className="flex flex-col gap-3">
            <div className="flex gap-2">
              {FIXTURE_PATIENTS.map((f) => (
                <button
                  key={f.id}
                  onClick={() => setFixtureId(f.id)}
                  className={`flex-1 border p-3 text-left ${f.id === fixtureId ? "border-neutral-900 dark:border-neutral-100" : "border-neutral-300 dark:border-neutral-700"}`}
                >
                  <div className="text-sm font-medium">{f.label}</div>
                  <div className="text-xs text-neutral-500 dark:text-neutral-400">{f.description}</div>
                </button>
              ))}
            </div>
          </section>
        )}

        {mode === "custom" && (
          <section className="flex flex-col gap-4">
            <div className="grid grid-cols-4 gap-3 text-sm">
              <label className="flex flex-col gap-1">
                age
                <input type="number" value={patient.age}
                  onChange={(e) => setPatient({ ...patient, age: Number(e.target.value) })}
                  className="border border-neutral-300 bg-transparent px-2 py-1 font-mono tabular-nums dark:border-neutral-700" />
              </label>
              <label className="flex flex-col gap-1">
                sex
                <select value={patient.sex}
                  onChange={(e) => setPatient({ ...patient, sex: e.target.value as "male" | "female" })}
                  className="border border-neutral-300 bg-transparent px-2 py-1 dark:border-neutral-700">
                  <option value="female">female</option>
                  <option value="male">male</option>
                </select>
              </label>
              <label className="flex flex-col gap-1">
                weight (kg)
                <input type="number" value={patient.weight_kg}
                  onChange={(e) => setPatient({ ...patient, weight_kg: Number(e.target.value) })}
                  className="border border-neutral-300 bg-transparent px-2 py-1 font-mono tabular-nums dark:border-neutral-700" />
              </label>
              <label className="flex flex-col gap-1">
                eGFR
                <input type="number" value={patient.egfr ?? ""}
                  placeholder="not recorded"
                  onChange={(e) => setPatient({
                    ...patient,
                    egfr: e.target.value === "" ? null : Number(e.target.value),
                    egfr_measured_at: e.target.value === "" ? null : new Date().toISOString().slice(0, 10),
                  })}
                  className="border border-neutral-300 bg-transparent px-2 py-1 font-mono tabular-nums placeholder:text-xs dark:border-neutral-700" />
              </label>
            </div>
            <p className="text-xs text-neutral-500 dark:text-neutral-400">
              leave eGFR blank to see how the auditor handles a renal check it cannot evaluate.
            </p>

            <h2 className="text-sm text-neutral-500 dark:text-neutral-400">regimen</h2>
            <RegimenEntryTable regimen={regimen} onChange={setRegimen} />
          </section>
        )}

        <section>
          <h2 className="mb-3 text-sm text-neutral-500 dark:text-neutral-400">regimen preview</h2>
          {activeRegimen.length === 0 ? (
            <p className="text-sm text-neutral-500 dark:text-neutral-400">no medications entered</p>
          ) : (
            <RegimenTable regimen={activeRegimen} />
          )}
        </section>

        <div>
          <button
            onClick={runConsultation}
            disabled={starting || activeRegimen.length === 0}
            className="border border-neutral-900 px-4 py-2 text-sm font-medium disabled:opacity-40 dark:border-neutral-100"
          >
            {starting ? "starting…" : "run consultation"}
          </button>
          {error && <p className="mt-2 text-xs text-red-700 dark:text-red-400">{error}</p>}
        </div>
      </div>
    </div>
  );
}
