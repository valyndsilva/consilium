# Consilium

A multi-agent deprescribing review system.

An elderly patient on fourteen medications across five conditions, each drug
prescribed by a different specialist who never spoke to the others. Consilium
simulates the meeting they should have had.

Specialty advocate agents defend their own prescriptions in isolated context. A
mediator proposes a reduced regimen. A deterministic auditor verifies that
regimen against published clinical criteria before a clinician signs off.

**No LLM produces a verdict.** Agents extract, argue and explain. Code decides.

---

## What this does and does not do

| Does | Does not |
| --- | --- |
| Surfaces medication conflicts for clinical review | Recommend or prescribe treatment |
| Cites every finding to a published criterion | Assert anything it cannot evidence |
| Names the specific datum missing when it cannot evaluate | Assume or impute missing values |
| Runs on synthetic patients | Accept or store real patient data |
| Produces a shortlist for a pharmacist or prescriber | Replace clinical judgement |

Every patient in this repository is synthetic and hand-authored. Consilium is a
decision support prototype for clinicians, not a patient-facing service.

---

## Workflow

```mermaid
flowchart TD
    A[Patient profile] --> B[Regimen extractor]
    B --> C[Indication mapper]
    C --> D{Fan out by specialty}

    D --> E1[Cardiology advocate]
    D --> E2[Respiratory advocate]
    D --> E3[Renal advocate]
    D --> E4[Falls and frailty advocate]
    D --> E5[Psychiatry advocate]

    E1 & E2 & E3 & E4 & E5 --> F[Mediator]
    F --> G[Auditor]

    G -->|findings| H{Resolved?}
    H -->|no, pass 1| F
    H -->|yes| I[Coverage floor]
    I -->|fails| J[Escalate]
    I -->|passes| K[Clinician sign-off]
    K --> L[Report]

    G -.calls.-> M[(Clinical reference data)]
    E1 & E2 & E3 & E4 & E5 -.retrieve.-> N[(Guideline corpus)]
```

Advocates are instantiated dynamically, one per specialty present in the
regimen, and run concurrently. Revision is capped at two passes. If conflicts
remain unresolved after the second pass the run escalates rather than iterating.

### Sign-off gate

```mermaid
sequenceDiagram
    participant U as Clinician
    participant A as FastAPI
    participant G as LangGraph
    participant D as Postgres

    U->>A: POST /consults
    A->>G: start run
    G->>D: checkpoint each node
    G-->>U: stream events (SSE)
    G->>D: interrupt, persist state
    Note over G,D: process may restart here
    U->>A: POST /consults/{id}/approve
    A->>G: resume from checkpoint
    G-->>U: stream remaining events
```

State persists at every node. The gate survives a process restart and resumes
from a separate request.

---

## Agents

Five fixed types plus one advocate per specialty present. A typical complex
patient touches four to six specialties, so nine to eleven instances per run.

| Agent | Instances | Responsibility |
| --- | --- | --- |
| Regimen extractor | 1 | Profile into typed drug entries |
| Indication mapper | 1 | Links drugs to conditions, flags undocumented indications |
| Specialty advocate | N | Defends its own prescriptions, isolated context |
| Mediator | 1 | Proposes the reduced regimen, resolves conflicts, writes the ledger |
| Report writer | 1 | Clinician-facing output with citations |

The auditor and the coverage floor are **not** agents. Both are pure Python.

---

## Deterministic checks

Seven checks, zero LLM calls, each citing a published source.

| Check | Verifies | Source |
| --- | --- | --- |
| Interaction | Drug-drug interactions, severity graded | openFDA |
| Renal dosing | Doses against eGFR thresholds | Published thresholds |
| Anticholinergic burden | Cumulative score against scale | Published scale |
| STOPP/START | Criteria as typed predicates | Published criteria |
| Duplicate class | Two drugs, same therapeutic class | Class taxonomy |
| Prescribing cascade | Drug treating another drug's side effect | Published cascade pairs |
| Coverage floor | Every active condition still treated | Derived from profile |

Each produces a structured `Finding` with rule id, severity, affected drugs,
evidence, citation and a human-readable message.

### Verdict states

| State | Meaning |
| --- | --- |
| `pass` | Checked against reference data, no issue |
| `fail` | Criterion met, flagged for review with evidence |
| `undetermined` | Cannot evaluate, with the missing datum named |

`undetermined` is the important one. A profile with no eGFR returns "cannot
evaluate renal dosing, no eGFR recorded" rather than an assumed value.

---

## Stack

| Layer | Choice | Reason |
| --- | --- | --- |
| Orchestration | LangGraph | Conditional edges, checkpointing, interrupts |
| API | FastAPI | Async-native, matches the concurrent fan-out |
| Types | Pydantic v2 | One vocabulary for state and structured output |
| Database | Supabase Postgres, pgvector | App data, checkpoints and embeddings in one place |
| Migrations | Alembic | Schema versioning from phase 3 onward |
| Inference | Groq (advocates), stronger model (extraction, mediation, report) | Split by task difficulty |
| Frontend | Next.js, TypeScript, Tailwind | Server components by default |
| Streaming | Server-sent events | One-directional, no WebSocket state to manage |
| Tracing | LangSmith, plus first-party trace view | |
| Hosting | Vercel and Render | Free tier throughout |

### Not used

| Omitted | Why |
| --- | --- |
| Separate vector store | Corpus is small, pgvector is sufficient. One database, one backup story |
| Task queue | LangGraph's checkpointer already provides durable execution |
| Redis | Nothing needs a cache Postgres cannot hold |
| LangChain beyond LangGraph | Agents are prompt plus parse in plain Python |
| ECS Fargate | Around $50 per month in fixed ALB and NAT gateway overhead before compute. Container stays portable and the path is documented in `docs/deploy-aws.md` |

---

## Running locally

```bash
git clone <repo> && cd consilium
uv sync
cp .env.example .env          # add Groq key and Supabase connection strings
uv run alembic upgrade head
uv run uvicorn api.main:app --reload
```

```bash
cd web && npm install && npm run dev
```

Run the auditor alone against a fixture, no model calls and no cost:

```bash
uv run python -m api.audit.cli --patient fixtures/patient_b.json
```

---

## Fixtures

| Patient | Drugs | Specialties | Planted |
| --- | --- | --- | --- |
| A, moderate | 9 | 3 | 4 findings |
| B, complex | 14 | 5 | Cascade, interaction, renal issue, one undeterminable |
| C, near-clean | 6 | 2 | 1 minor finding |

Patient C exists to prove the system does not over-flag. A tool that flags
everything is as useless as one that flags nothing.

---

## Results

Measured over ten fixture cases. Baseline is a single agent given the whole
profile in one call.

| Metric | Single agent | Consilium |
| --- | --- | --- |
| Findings caught | | |
| Findings missed | | |
| False positives | | |
| Uncited findings | | 0 |
| Undetermined correctly flagged | | |
| Wall clock, median | | |
| Cost per run | | |

Fan-out timing, concurrent against sequential, is recorded in
`docs/decisions/`.

---

## Structure

```
api/
  graph/         LangGraph nodes, state, assembly
  agents/        prompt plus parse, one per type
  audit/         the seven checks, zero LLM calls
  retrieval/     guideline corpus and search
  db/            models, migrations, checkpointer
data/            snapshotted clinical reference data
fixtures/        synthetic patients
evals/           cases and expected findings
web/             Next.js
docs/            plan, design, decisions
```

`audit/` may not import from `agents/`. That directional constraint is the spine
of the architecture: the layer that decides cannot depend on the layer that
argues.

---

## Limitations

The clinical reference data is a dated snapshot with documented coverage gaps,
listed in `data/README.md`. Interaction data is not exhaustive. STOPP/START
criteria are transcribed as predicates and some rules requiring clinical context
are deliberately omitted rather than approximated.

Consilium has not been clinically validated and is not a medical device.

---

## Licence

MIT
