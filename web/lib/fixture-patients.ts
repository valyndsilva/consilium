// Mirrors fixtures/patient_{a,b,c}.py. See fixtures/README.md for what was
// planted in each and why. Committed static data for the pre-seeded demo.

import type { DrugEntry, Patient } from "./types";

export interface FixturePatient {
  id:
    | "patient-a" | "patient-b" | "patient-c" | "patient-d" | "patient-e"
    | "patient-f" | "patient-g" | "patient-h" | "patient-i";
  label: string;
  description: string;
  patient: Patient;
  regimen: DrugEntry[];
}

const patientA: Patient = {
  age: 79, sex: "female", weight_kg: 68.0,
  egfr: 70.0, egfr_measured_at: "2026-05-20",
  conditions: [
    { id: "a-hypertension", name: "hypertension", active: true },
    { id: "a-hyperlipidemia", name: "hyperlipidemia", active: true },
    { id: "a-depression", name: "depression", active: true },
    { id: "a-anxiety", name: "generalized anxiety disorder", active: true },
    { id: "a-osteoarthritis", name: "osteoarthritis", active: true },
    { id: "a-gout", name: "gout", active: true },
    { id: "a-pmr", name: "polymyalgia rheumatica", active: true },
  ],
  events: [{ type: "fall", occurred_at: "2026-05-10", description: "fall at home, no injury" }],
  labs: {},
};

const regimenA: DrugEntry[] = [
  { id: "a-furosemide", substance: "furosemide", dose: 40, unit: "mg", frequency: "once daily", route: "oral", started: "2010-01-01", prescriber_specialty: "cardiology", indication_ref: null },
  { id: "a-amlodipine", substance: "amlodipine", dose: 5, unit: "mg", frequency: "once daily", route: "oral", started: "2015-01-01", prescriber_specialty: "cardiology", indication_ref: "a-hypertension" },
  { id: "a-atorvastatin", substance: "atorvastatin", dose: 20, unit: "mg", frequency: "once daily", route: "oral", started: "2016-01-01", prescriber_specialty: "cardiology", indication_ref: "a-hyperlipidemia" },
  { id: "a-citalopram", substance: "citalopram", dose: 20, unit: "mg", frequency: "once daily", route: "oral", started: "2018-01-01", prescriber_specialty: "psychiatry", indication_ref: "a-depression" },
  { id: "a-sertraline", substance: "sertraline", dose: 50, unit: "mg", frequency: "once daily", route: "oral", started: "2023-06-01", prescriber_specialty: "psychiatry", indication_ref: "a-depression" },
  { id: "a-diazepam", substance: "diazepam", dose: 5, unit: "mg", frequency: "at night", route: "oral", started: "2012-01-01", prescriber_specialty: "psychiatry", indication_ref: "a-anxiety" },
  { id: "a-ibuprofen", substance: "ibuprofen", dose: 400, unit: "mg", frequency: "three times daily", route: "oral", started: "2026-01-01", prescriber_specialty: "rheumatology", indication_ref: "a-osteoarthritis" },
  { id: "a-allopurinol", substance: "allopurinol", dose: 100, unit: "mg", frequency: "once daily", route: "oral", started: "2019-01-01", prescriber_specialty: "rheumatology", indication_ref: "a-gout" },
  { id: "a-prednisone", substance: "prednisone", dose: 5, unit: "mg", frequency: "once daily", route: "oral", started: "2024-01-01", prescriber_specialty: "rheumatology", indication_ref: "a-pmr" },
];

const patientB: Patient = {
  age: 87, sex: "male", weight_kg: 71.0,
  egfr: null, egfr_measured_at: null,
  conditions: [
    { id: "b-afib", name: "atrial fibrillation", active: true },
    { id: "b-hf", name: "heart failure", active: true },
    { id: "b-hyperlipidemia", name: "hyperlipidemia", active: true },
    { id: "b-hypothyroid", name: "hypothyroidism", active: true },
    { id: "b-t2dm", name: "type 2 diabetes", active: true },
    { id: "b-depression", name: "depression", active: true },
    { id: "b-bpsd", name: "behavioural disturbance in dementia", active: true },
    { id: "b-anxiety", name: "generalized anxiety disorder", active: true },
    { id: "b-parkinsons", name: "Parkinson's disease", active: true },
    { id: "b-urinary", name: "urinary incontinence", active: true },
    { id: "b-bph", name: "benign prostatic hyperplasia", active: true },
    { id: "b-cognitive", name: "mild cognitive impairment", active: true },
  ],
  events: [],
  labs: {},
};

const regimenB: DrugEntry[] = [
  { id: "b-digoxin", substance: "digoxin", dose: 125, unit: "mcg", frequency: "once daily", route: "oral", started: "2015-01-01", prescriber_specialty: "cardiology", indication_ref: "b-hf" },
  { id: "b-furosemide", substance: "furosemide", dose: 40, unit: "mg", frequency: "once daily", route: "oral", started: "2015-03-01", prescriber_specialty: "cardiology", indication_ref: "b-hf" },
  { id: "b-warfarin", substance: "warfarin", dose: 5, unit: "mg", frequency: "once daily", route: "oral", started: "2014-01-01", prescriber_specialty: "cardiology", indication_ref: "b-afib" },
  { id: "b-atorvastatin", substance: "atorvastatin", dose: 40, unit: "mg", frequency: "once daily", route: "oral", started: "2013-01-01", prescriber_specialty: "cardiology", indication_ref: "b-hyperlipidemia" },
  { id: "b-levothyroxine", substance: "levothyroxine", dose: 75, unit: "mcg", frequency: "once daily", route: "oral", started: "2010-01-01", prescriber_specialty: "endocrinology", indication_ref: "b-hypothyroid" },
  { id: "b-glipizide", substance: "glipizide", dose: 5, unit: "mg", frequency: "once daily", route: "oral", started: "2017-01-01", prescriber_specialty: "endocrinology", indication_ref: "b-t2dm" },
  { id: "b-citalopram", substance: "citalopram", dose: 20, unit: "mg", frequency: "once daily", route: "oral", started: "2019-01-01", prescriber_specialty: "psychiatry", indication_ref: "b-depression" },
  { id: "b-quetiapine", substance: "quetiapine", dose: 25, unit: "mg", frequency: "at night", route: "oral", started: "2024-01-01", prescriber_specialty: "psychiatry", indication_ref: "b-bpsd" },
  { id: "b-amitriptyline", substance: "amitriptyline", dose: 25, unit: "mg", frequency: "at night", route: "oral", started: "2011-01-01", prescriber_specialty: "psychiatry", indication_ref: null },
  { id: "b-lorazepam", substance: "lorazepam", dose: 1, unit: "mg", frequency: "twice daily", route: "oral", started: "2020-01-01", prescriber_specialty: "psychiatry", indication_ref: null },
  { id: "b-donepezil", substance: "donepezil", dose: 10, unit: "mg", frequency: "once daily", route: "oral", started: "2025-06-01", prescriber_specialty: "neurology", indication_ref: null },
  { id: "b-levodopa", substance: "levodopa-carbidopa", dose: 100, unit: "mg", frequency: "three times daily", route: "oral", started: "2021-01-01", prescriber_specialty: "neurology", indication_ref: "b-parkinsons" },
  { id: "b-oxybutynin", substance: "oxybutynin", dose: 5, unit: "mg", frequency: "twice daily", route: "oral", started: "2023-01-01", prescriber_specialty: "urology", indication_ref: "b-urinary" },
  { id: "b-tamsulosin", substance: "tamsulosin", dose: 0.4, unit: "mg", frequency: "once daily", route: "oral", started: "2018-01-01", prescriber_specialty: "urology", indication_ref: "b-bph" },
];

const patientC: Patient = {
  age: 71, sex: "male", weight_kg: 82.0,
  egfr: 65.0, egfr_measured_at: "2026-05-15",
  conditions: [
    { id: "c-gout", name: "gout", active: true },
    { id: "c-afib", name: "atrial fibrillation", active: true },
    { id: "c-hypothyroid", name: "hypothyroidism", active: true },
    { id: "c-hypertension", name: "hypertension", active: true },
    { id: "c-hyperlipidemia", name: "hyperlipidemia", active: true },
    { id: "c-bph", name: "benign prostatic hyperplasia", active: true },
  ],
  events: [],
  labs: {},
};

const regimenC: DrugEntry[] = [
  { id: "c-allopurinol", substance: "allopurinol", dose: 100, unit: "mg", frequency: "once daily", route: "oral", started: "2018-01-01", prescriber_specialty: "rheumatology", indication_ref: "c-gout" },
  { id: "c-warfarin", substance: "warfarin", dose: 5, unit: "mg", frequency: "once daily", route: "oral", started: "2017-01-01", prescriber_specialty: "cardiology", indication_ref: "c-afib" },
  { id: "c-levothyroxine", substance: "levothyroxine", dose: 100, unit: "mcg", frequency: "once daily", route: "oral", started: "2012-01-01", prescriber_specialty: "endocrinology", indication_ref: "c-hypothyroid" },
  { id: "c-lisinopril", substance: "lisinopril", dose: 10, unit: "mg", frequency: "once daily", route: "oral", started: "2015-01-01", prescriber_specialty: "cardiology", indication_ref: "c-hypertension" },
  { id: "c-atorvastatin", substance: "atorvastatin", dose: 20, unit: "mg", frequency: "once daily", route: "oral", started: "2016-01-01", prescriber_specialty: "cardiology", indication_ref: "c-hyperlipidemia" },
  { id: "c-tamsulosin", substance: "tamsulosin", dose: 0.4, unit: "mg", frequency: "once daily", route: "oral", started: "2020-01-01", prescriber_specialty: "urology", indication_ref: "c-bph" },
];

const patientD: Patient = {
  age: 84, sex: "male", weight_kg: 75.0,
  egfr: 25.0, egfr_measured_at: "2026-05-25",
  conditions: [
    { id: "d-afib", name: "atrial fibrillation", active: true },
    { id: "d-neuropathic-pain", name: "neuropathic pain", active: true },
  ],
  events: [],
  labs: {},
};

const regimenD: DrugEntry[] = [
  { id: "d-digoxin", substance: "digoxin", dose: 125, unit: "mcg", frequency: "once daily", route: "oral", started: "2018-01-01", prescriber_specialty: "cardiology", indication_ref: "d-afib" },
  { id: "d-gabapentin", substance: "gabapentin", dose: 300, unit: "mg", frequency: "three times daily", route: "oral", started: "2020-01-01", prescriber_specialty: "neurology", indication_ref: "d-neuropathic-pain" },
];

const patientE: Patient = {
  age: 81, sex: "female", weight_kg: 60.0,
  egfr: 70.0, egfr_measured_at: "2026-05-20",
  conditions: [
    { id: "e-anxiety", name: "generalized anxiety disorder", active: true },
    { id: "e-insomnia", name: "insomnia", active: true },
    { id: "e-depression", name: "depression", active: true },
    { id: "e-hypertension", name: "hypertension", active: true },
  ],
  events: [{ type: "fall", occurred_at: "2026-05-15", description: "fall at home, no injury" }],
  labs: {},
};

const regimenE: DrugEntry[] = [
  { id: "e-diazepam", substance: "diazepam", dose: 5, unit: "mg", frequency: "at night", route: "oral", started: "2015-01-01", prescriber_specialty: "psychiatry", indication_ref: "e-anxiety" },
  { id: "e-lorazepam", substance: "lorazepam", dose: 1, unit: "mg", frequency: "twice daily", route: "oral", started: "2021-01-01", prescriber_specialty: "psychiatry", indication_ref: "e-insomnia" },
  { id: "e-amitriptyline", substance: "amitriptyline", dose: 25, unit: "mg", frequency: "at night", route: "oral", started: "2010-01-01", prescriber_specialty: "psychiatry", indication_ref: "e-depression" },
  { id: "e-lisinopril", substance: "lisinopril", dose: 10, unit: "mg", frequency: "once daily", route: "oral", started: "2016-01-01", prescriber_specialty: "cardiology", indication_ref: "e-hypertension" },
];

const patientF: Patient = {
  age: 88, sex: "male", weight_kg: 70.0,
  egfr: 65.0, egfr_measured_at: "2026-05-18",
  conditions: [
    { id: "f-bpsd", name: "behavioural disturbance in dementia", active: true },
  ],
  events: [{ type: "fall", occurred_at: "2026-05-12", description: "fall in the bathroom" }],
  labs: {},
};

const regimenF: DrugEntry[] = [
  { id: "f-quetiapine", substance: "quetiapine", dose: 25, unit: "mg", frequency: "at night", route: "oral", started: "2023-01-01", prescriber_specialty: "psychiatry", indication_ref: "f-bpsd" },
  { id: "f-omeprazole", substance: "omeprazole", dose: 20, unit: "mg", frequency: "once daily", route: "oral", started: "2015-01-01", prescriber_specialty: "gastroenterology", indication_ref: null },
];

const patientG: Patient = {
  age: 76, sex: "female", weight_kg: 65.0,
  egfr: 45.0, egfr_measured_at: "2026-05-22",
  conditions: [
    { id: "g-osteoarthritis", name: "osteoarthritis", active: true },
    { id: "g-hypertension", name: "hypertension", active: true },
  ],
  events: [],
  labs: {},
};

const regimenG: DrugEntry[] = [
  { id: "g-ibuprofen", substance: "ibuprofen", dose: 400, unit: "mg", frequency: "three times daily", route: "oral", started: "2020-01-01", prescriber_specialty: "rheumatology", indication_ref: "g-osteoarthritis" },
  { id: "g-amlodipine", substance: "amlodipine", dose: 5, unit: "mg", frequency: "once daily", route: "oral", started: "2021-01-01", prescriber_specialty: "cardiology", indication_ref: "g-hypertension" },
];

const patientH: Patient = {
  age: 79, sex: "male", weight_kg: 72.0,
  egfr: 68.0, egfr_measured_at: "2026-05-19",
  conditions: [
    { id: "h-gastroparesis", name: "gastroparesis", active: true },
    { id: "h-parkinsons", name: "Parkinson's disease", active: true },
  ],
  events: [],
  labs: {},
};

const regimenH: DrugEntry[] = [
  { id: "h-metoclopramide", substance: "metoclopramide", dose: 10, unit: "mg", frequency: "three times daily", route: "oral", started: "2019-01-01", prescriber_specialty: "gastroenterology", indication_ref: "h-gastroparesis" },
  { id: "h-levodopa", substance: "levodopa-carbidopa", dose: 100, unit: "mg", frequency: "three times daily", route: "oral", started: "2022-01-01", prescriber_specialty: "neurology", indication_ref: "h-parkinsons" },
];

const patientI: Patient = {
  age: 68, sex: "male", weight_kg: 80.0,
  egfr: 85.0, egfr_measured_at: "2026-05-15",
  conditions: [
    { id: "i-hypertension", name: "hypertension", active: true },
    { id: "i-hyperlipidemia", name: "hyperlipidemia", active: true },
    { id: "i-hypothyroid", name: "hypothyroidism", active: true },
    { id: "i-t2dm", name: "type 2 diabetes", active: true },
  ],
  events: [],
  labs: {},
};

const regimenI: DrugEntry[] = [
  { id: "i-lisinopril", substance: "lisinopril", dose: 10, unit: "mg", frequency: "once daily", route: "oral", started: "2018-01-01", prescriber_specialty: "cardiology", indication_ref: "i-hypertension" },
  { id: "i-atorvastatin", substance: "atorvastatin", dose: 20, unit: "mg", frequency: "once daily", route: "oral", started: "2019-01-01", prescriber_specialty: "cardiology", indication_ref: "i-hyperlipidemia" },
  { id: "i-levothyroxine", substance: "levothyroxine", dose: 75, unit: "mcg", frequency: "once daily", route: "oral", started: "2015-01-01", prescriber_specialty: "endocrinology", indication_ref: "i-hypothyroid" },
  { id: "i-metformin", substance: "metformin", dose: 500, unit: "mg", frequency: "twice daily", route: "oral", started: "2017-01-01", prescriber_specialty: "endocrinology", indication_ref: "i-t2dm" },
];

export const FIXTURE_PATIENTS: FixturePatient[] = [
  {
    id: "patient-c",
    label: "6 medications",
    description: "gout, atrial fibrillation, hypertension — a straightforward regimen with one flag to review.",
    patient: patientC,
    regimen: regimenC,
  },
  {
    id: "patient-a",
    label: "9 medications",
    description: "psychiatry and rheumatology overlap: a duplicate antidepressant and a fall-risk sedative.",
    patient: patientA,
    regimen: regimenA,
  },
  {
    id: "patient-b",
    label: "14 medications",
    description: "five specialists, no eGFR (kidney function) on file — a drug interaction, a prescribing cascade, and one renal-dosing check left undetermined.",
    patient: patientB,
    regimen: regimenB,
  },
  {
    id: "patient-d",
    label: "2 medications",
    description: "severe kidney impairment — two doses that need adjusting, and a missing anticoagulant for atrial fibrillation.",
    patient: patientD,
    regimen: regimenD,
  },
  {
    id: "patient-e",
    label: "4 medications",
    description: "two benzodiazepines and a tricyclic antidepressant, all still prescribed after a recent fall.",
    patient: patientE,
    regimen: regimenE,
  },
  {
    id: "patient-f",
    label: "2 medications",
    description: "an antipsychotic started after a fall, and a stomach-acid reducer nobody's revisited since 2015.",
    patient: patientF,
    regimen: regimenF,
  },
  {
    id: "patient-g",
    label: "2 medications",
    description: "an anti-inflammatory in reduced kidney function — and the blood pressure drug added to treat the side effect it caused.",
    patient: patientG,
    regimen: regimenG,
  },
  {
    id: "patient-h",
    label: "2 medications",
    description: "a nausea drug's tremor side effect, read as new Parkinson's disease and treated instead of reconsidered.",
    patient: patientH,
    regimen: regimenH,
  },
  {
    id: "patient-i",
    label: "4 medications",
    description: "a well-matched regimen with nothing to flag — proves the system doesn't invent problems that aren't there.",
    patient: patientI,
    regimen: regimenI,
  },
];
