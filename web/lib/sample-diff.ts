import type { RegimenChange } from "./types";
import { sampleRegimen } from "./sample-regimen";

// Hand-authored before/after change set for the diff demo. No mediator
// exists yet, phase 5 replaces this with real proposal output.
export const sampleChanges: RegimenChange[] = [
  {
    id: "change-01",
    drugRef: "drug-04",
    action: "stop",
    from: "5mg",
    to: null,
    reason: "duplicate CNS depressant with citalopram, fall risk",
  },
  {
    id: "change-02",
    drugRef: "drug-05",
    action: "reduce",
    from: "400mg",
    to: "200mg",
    reason: "renal dose adjustment",
  },
];

export const afterRegimen = sampleRegimen.filter(
  (drug) => !sampleChanges.some((c) => c.drugRef === drug.id && c.action === "stop")
);
