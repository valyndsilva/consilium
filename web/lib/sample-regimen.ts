import type { DrugEntry } from "./types";

// Hand-authored five-drug sample for the phase 0 frontend slice. Not a
// fixture patient: those are built in phase 3 with planted findings.
export const sampleRegimen: DrugEntry[] = [
  {
    id: "drug-01",
    substance: "amlodipine",
    dose: 10,
    unit: "mg",
    frequency: "once daily",
    route: "oral",
    started: "2018-03-11",
    prescriberSpecialty: "cardiology",
  },
  {
    id: "drug-02",
    substance: "metformin",
    dose: 500,
    unit: "mg",
    frequency: "twice daily",
    route: "oral",
    started: "2015-07-02",
    prescriberSpecialty: "endocrinology",
  },
  {
    id: "drug-03",
    substance: "citalopram",
    dose: 20,
    unit: "mg",
    frequency: "once daily",
    route: "oral",
    started: "2021-01-19",
    prescriberSpecialty: "psychiatry",
  },
  {
    id: "drug-04",
    substance: "diazepam",
    dose: 5,
    unit: "mg",
    frequency: "at night",
    route: "oral",
    started: "2022-09-05",
    prescriberSpecialty: "psychiatry",
  },
  {
    id: "drug-05",
    substance: "ibuprofen",
    dose: 400,
    unit: "mg",
    frequency: "three times daily",
    route: "oral",
    started: "2023-11-30",
    prescriberSpecialty: "rheumatology",
  },
];
