"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { RegimenTable } from "@/components/RegimenTable";
import { RegimenEntryTable } from "@/components/RegimenEntryTable";
import { Notice } from "@/components/Notice";
import { FIXTURE_PATIENTS } from "@/lib/fixture-patients";
import { errorMessage, startConsult } from "@/lib/api";
import type { DrugEntry, Patient } from "@/lib/types";
import { CARD } from "@/lib/ui";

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
    } catch (caught) {
      setError(errorMessage(
        caught, "could not start the consultation. is the API running on :8000?",
      ));
      setStarting(false);
    }
  }

  return (
    <div className="min-h-full bg-neutral-50 font-sans text-neutral-900 dark:bg-neutral-950 dark:text-neutral-100">
      <div className="mx-auto flex max-w-5xl flex-col gap-10 px-8 py-12">
        {/* header */}
        <header className="flex flex-col gap-8 border-b border-neutral-200 pb-10 dark:border-neutral-800">
          <div className="grid grid-cols-1 gap-10 lg:grid-cols-[1.1fr_0.9fr] lg:items-center">
            {/* copy */}
            <div>
              <div className="flex items-baseline justify-between">
                <h1 className="text-5xl font-semibold tracking-tight text-neutral-950 dark:text-neutral-50">
                  consilium
                </h1>
                <a href="/consults" className="text-xs text-neutral-500 underline dark:text-neutral-400">
                  past consultations
                </a>
              </div>
              <p className="mt-3 max-w-xl text-xl font-medium leading-snug text-neutral-800 dark:text-neutral-200">
                A drug prescribed to treat the side effect of another drug.{" "}
                <span className="text-neutral-500 dark:text-neutral-400">
                  Nobody caught it, because the specialists never compared notes.
                </span>
              </p>
              <p className="mt-4 max-w-xl text-sm leading-relaxed text-neutral-600 dark:text-neutral-400">
                The cardiologist&rsquo;s diuretic fighting the rheumatologist&rsquo;s NSAID. A second
                antidepressant duplicating one already prescribed. A drug still on the chart years
                after the fall that should have ended it. Consilium finds what a single reviewer
                misses, and cites the published criterion for every finding &mdash; never a guess.
                Nothing changes without a clinician&rsquo;s sign-off.
              </p>
            </div>

            {/* proof: the signature regimen diff, in miniature */}
            <div className={`${CARD} p-5`}>
              <p className="mb-3 text-[11px] uppercase tracking-wide text-neutral-500 dark:text-neutral-400">
                example finding
              </p>
              <table className="w-full border-collapse text-sm">
                <tbody>
                  <tr>
                    <td className="py-1.5 pr-3 text-neutral-400 line-through">diazepam 5mg, at night</td>
                    <td className="py-1.5 text-right font-mono text-xs tabular-nums text-neutral-500 dark:text-neutral-400">
                      stop
                    </td>
                  </tr>
                </tbody>
              </table>
              <div className="mt-3 border-l-2 border-red-700/60 pl-2 text-xs text-neutral-600 dark:border-red-400/60 dark:text-neutral-400">
                <span className="font-medium text-neutral-800 dark:text-neutral-200">high &mdash; </span>
                a sleeping pill, still on the chart three months after the fall it likely caused
              </div>
              <p className="mt-2 text-[11px] text-neutral-400 dark:text-neutral-500">
                meets STOPP-D5 &middot; O&rsquo;Mahony et al., STOPP/START criteria v2, Age and Ageing 2015
              </p>
            </div>
          </div>
        </header>

        {/* mode toggle */}
        <div className="inline-flex w-fit gap-1 rounded-lg border border-neutral-200 bg-white p-1 text-sm shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
          <button
            onClick={() => setMode("fixture")}
            className={`rounded-md px-4 py-2 transition-colors ${
              mode === "fixture"
                ? "bg-neutral-900 text-neutral-50 dark:bg-neutral-100 dark:text-neutral-900"
                : "text-neutral-600 hover:bg-neutral-100 dark:text-neutral-400 dark:hover:bg-neutral-800"
            }`}
          >
            try a sample patient
          </button>
          <button
            onClick={() => setMode("custom")}
            className={`rounded-md px-4 py-2 transition-colors ${
              mode === "custom"
                ? "bg-neutral-900 text-neutral-50 dark:bg-neutral-100 dark:text-neutral-900"
                : "text-neutral-600 hover:bg-neutral-100 dark:text-neutral-400 dark:hover:bg-neutral-800"
            }`}
          >
            enter your own regimen
          </button>
        </div>

        {/* fixture selection */}
        {mode === "fixture" && (
          <section>
            <h2 className="mb-3 text-xs font-medium uppercase tracking-wide text-neutral-500 dark:text-neutral-400">
              step 1 — choose a patient
            </h2>
            <div className="grid grid-cols-3 gap-3">
              {FIXTURE_PATIENTS.map((f) => {
                const selected = f.id === fixtureId;
                return (
                  <button
                    key={f.id}
                    onClick={() => setFixtureId(f.id)}
                    aria-pressed={selected}
                    className={`flex flex-col gap-1.5 rounded-lg border bg-white p-4 text-left shadow-sm transition-all dark:bg-neutral-900 ${
                      selected
                        ? "border-neutral-900 ring-1 ring-neutral-900 dark:border-neutral-100 dark:ring-neutral-100"
                        : "border-neutral-200 hover:border-neutral-300 hover:shadow-md dark:border-neutral-800 dark:hover:border-neutral-700"
                    }`}
                  >
                    <div className="flex items-center gap-2">
                      <span
                        aria-hidden
                        className={`block h-2.5 w-2.5 rounded-full border ${
                          selected
                            ? "border-neutral-900 bg-neutral-900 dark:border-neutral-100 dark:bg-neutral-100"
                            : "border-neutral-400 dark:border-neutral-600"
                        }`}
                      />
                      <span className="text-sm font-medium">{f.label}</span>
                    </div>
                    <p className="text-xs leading-snug text-neutral-500 dark:text-neutral-400">
                      {f.description}
                    </p>
                  </button>
                );
              })}
            </div>
          </section>
        )}

        {/* custom entry */}
        {mode === "custom" && (
          <section className="flex flex-col gap-5">
            <div>
              <h2 className="mb-3 text-xs font-medium uppercase tracking-wide text-neutral-500 dark:text-neutral-400">
                step 1 — patient
              </h2>
              <div className={`grid grid-cols-4 gap-3 p-5 text-sm ${CARD}`}>
                <label className="flex flex-col gap-1">
                  <span className="text-xs text-neutral-500 dark:text-neutral-400">age</span>
                  <input type="number" value={patient.age}
                    onChange={(e) => setPatient({ ...patient, age: Number(e.target.value) })}
                    className="rounded-md border border-neutral-300 bg-transparent px-2.5 py-1.5 font-mono tabular-nums outline-none focus:border-neutral-900 focus:ring-1 focus:ring-neutral-900 dark:border-neutral-700 dark:focus:border-neutral-100 dark:focus:ring-neutral-100" />
                </label>
                <label className="flex flex-col gap-1">
                  <span className="text-xs text-neutral-500 dark:text-neutral-400">sex</span>
                  <select value={patient.sex}
                    onChange={(e) => setPatient({ ...patient, sex: e.target.value as "male" | "female" })}
                    className="appearance-none rounded-md border border-neutral-300 bg-[url('data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20viewBox%3D%220%200%2020%2020%22%20fill%3D%22%23737373%22%3E%3Cpath%20d%3D%22M5.5%207.5l4.5%205%204.5-5z%22%2F%3E%3C%2Fsvg%3E')] bg-size-[14px] bg-position-[right_0.5rem_center] bg-no-repeat px-2.5 py-1.5 pr-6 outline-none focus:border-neutral-900 focus:ring-1 focus:ring-neutral-900 dark:border-neutral-700 dark:focus:border-neutral-100 dark:focus:ring-neutral-100">
                    <option value="female">female</option>
                    <option value="male">male</option>
                  </select>
                </label>
                <label className="flex flex-col gap-1">
                  <span className="text-xs text-neutral-500 dark:text-neutral-400">weight (kg)</span>
                  <input type="number" value={patient.weight_kg}
                    onChange={(e) => setPatient({ ...patient, weight_kg: Number(e.target.value) })}
                    className="rounded-md border border-neutral-300 bg-transparent px-2.5 py-1.5 font-mono tabular-nums outline-none focus:border-neutral-900 focus:ring-1 focus:ring-neutral-900 dark:border-neutral-700 dark:focus:border-neutral-100 dark:focus:ring-neutral-100" />
                </label>
                <label className="flex flex-col gap-1">
                  <span className="text-xs text-neutral-500 dark:text-neutral-400">eGFR</span>
                  <input type="number" value={patient.egfr ?? ""}
                    placeholder="not recorded"
                    onChange={(e) => setPatient({
                      ...patient,
                      egfr: e.target.value === "" ? null : Number(e.target.value),
                      egfr_measured_at: e.target.value === "" ? null : new Date().toISOString().slice(0, 10),
                    })}
                    className="rounded-md border border-neutral-300 bg-transparent px-2.5 py-1.5 font-mono tabular-nums outline-none placeholder:text-xs placeholder:font-sans focus:border-neutral-900 focus:ring-1 focus:ring-neutral-900 dark:border-neutral-700 dark:focus:border-neutral-100 dark:focus:ring-neutral-100" />
                </label>
              </div>
              <p className="mt-2 text-xs text-neutral-500 dark:text-neutral-400">
                leave eGFR blank to see how the auditor handles a renal check it cannot evaluate.
              </p>
            </div>

            <div>
              <h2 className="mb-3 text-xs font-medium uppercase tracking-wide text-neutral-500 dark:text-neutral-400">
                step 2 — regimen
              </h2>
              <div className={`${CARD} p-5`}>
                <RegimenEntryTable regimen={regimen} onChange={setRegimen} />
              </div>
            </div>
          </section>
        )}

        {/* preview */}
        <section>
          <h2 className="mb-3 text-xs font-medium uppercase tracking-wide text-neutral-500 dark:text-neutral-400">
            {mode === "fixture" ? "regimen" : "step 3 — review"}
          </h2>
          {activeRegimen.length === 0 ? (
            <p className="rounded-lg border border-dashed border-neutral-300 px-4 py-6 text-center text-sm text-neutral-500 dark:border-neutral-700 dark:text-neutral-400">
              no medications entered yet
            </p>
          ) : (
            <RegimenTable regimen={activeRegimen} />
          )}
        </section>

        {/* run */}
        <div className="flex flex-col items-start gap-2 border-t border-neutral-200 pt-6 dark:border-neutral-800">
          <button
            onClick={runConsultation}
            disabled={starting || activeRegimen.length === 0}
            className="rounded-md bg-neutral-900 px-6 py-2.5 text-sm font-medium text-neutral-50 shadow-sm transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-30 dark:bg-neutral-100 dark:text-neutral-900"
          >
            {starting ? "starting consultation…" : "run consultation"}
          </button>
          <p className="text-xs text-neutral-500 dark:text-neutral-400">
            the specialists review the regimen and a mediator proposes changes. usually under a
            minute, then it waits for your approval before anything is finalised.
          </p>
          {error && <Notice>{error}</Notice>}
        </div>
      </div>
    </div>
  );
}
