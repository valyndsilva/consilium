# Consilium

A multi-agent medication review system: it catches the conflicts no single
clinician can see.

An elderly patient on fourteen medications across five conditions, each drug
prescribed by a different specialist who never spoke to the others. Consilium
simulates the meeting they should have had.

Specialty advocate agents defend their own prescriptions in isolated context,
each reasoning independently and never seeing another specialist's argument.
A mediator reconciles their positions into a proposed regimen. A deterministic
auditor, zero LLM calls, verifies every change against published clinical
criteria before a clinician signs off.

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

## How it works

```mermaid
flowchart LR
    A[Patient's current medications] --> B[Specialist agents each argue for their own drugs]
    B --> C[Mediator proposes a reduced regimen]
    C --> D[Deterministic checks verify every change against published data]
    D --> E{Clinician reviews}
    E -->|approve| F[Regimen updated]
    E -->|reject| G[Escalated, nothing changes]
```

The specialist agents never see each other's reasoning, so the disagreement
is real, not averaged away. The deterministic checks are the only thing that
can raise a finding: an agent can propose, but code decides. See Workflow
below for the full technical pipeline.

---

## Walkthrough

A clinician enters a regimen directly, no free text, no chat box:

![Blank regimen entry form](docs/images/enter-your-regimen-blank.png)
![Regimen entered: digoxin, diazepam, lorazepam, tramadol](docs/images/enter-your-regimen-filled.png)

Or picks one of the nine pre-seeded sample patients:

![Choosing a nine-medication sample patient](docs/images/sample-patient-data.png)

Advocates argue their own prescriptions in isolated context, the mediator
proposes changes cited to real findings, and nothing is final until a
clinician signs off:

![Sign-off required: approve or reject a proposed regimen change](docs/images/consult-1-sign-off-required-screen.png)
![Approved consult: report, regimen diff, findings and trade-off ledger](docs/images/consult-1-approved-consult.png)

A rejection is terminal, same as approval, and never silently discarded:

![Sign-off required for a different regimen: digoxin dose reduction, duplicate benzodiazepines](docs/images/consult-2-sign-off-required-screen.png)
![Rejected consult: escalated, unchanged regimen, full findings still shown](docs/images/consult-2-rejected-consult.png)

History lists the consults started in this browser, pending sign-offs sorted
first. A consult opens only in the browser that started it; see
`docs/decisions/0006-owner-tokens-for-consultations.md`:

![Consultation history: pending review flagged first, status pills, delete](docs/images/consultations-history.png)

Every run has a first-party trace: per-node latency, concurrent versus
sequential fan-out timing, token cost, and every deterministic check that ran:

![Trace view: advocate fan-out speed-up, per-node timing, cost, audit log](docs/images/consultations-trace.png)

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
    A-->>U: consult id and owner token
    A->>G: start run
    G->>D: checkpoint each node
    G-->>U: stream events (SSE)
    G->>D: interrupt, persist state
    Note over G,D: process may restart here
    U->>A: POST /consults/{id}/approve, with owner token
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
| Migrations | Alembic | Schema versioning, introduced once the schema stabilised |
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

Backend on `http://localhost:8000`, frontend on `http://localhost:3000`. Run a
consultation from the frontend, or drive the API directly against a fixture.

Run the auditor alone against a fixture, no model calls and no cost:

```bash
uv run python -c "from api.audit.run import run_audit; from fixtures.patient_b import patient_b; print(run_audit(*patient_b()))"
```

Run the tests. The ones for the AI usage budget and for resuming a saved
consultation need a Postgres server where they can create a temporary database,
and are skipped without one:

```bash
docker compose up -d
TEST_DATABASE_URL=postgresql://consilium:consilium@localhost:5432/consilium uv run pytest
cd web && npx playwright install chromium && npm test
```

---

## MCP server

Guideline retrieval is also exposed as a standalone MCP tool, `lookup_guidelines`,
served from `/mcp` alongside the API. Specialty advocates call it in-process;
it's also a real externally-reachable endpoint any MCP client can connect to.

With the backend already running (see above), in a separate terminal:

```bash
npx @modelcontextprotocol/inspector
```

Open the URL it prints, click **Add Servers**, and connect with transport
`Streamable HTTP` and URL `http://localhost:8000/mcp`:

![MCP Inspector connected to the consilium server](docs/images/mcp-inspector-connect.png)

In the Tools tab, call `lookup_guidelines` with a query, a specialty (one of
the values in `data/guidelines.py`, e.g. `cardiology`) and `top_k`:

![Calling lookup_guidelines with query, specialty and top_k](docs/images/mcp-inspector-call.png)

Real guideline excerpts come back, each with an id and a source citation:

![lookup_guidelines results with cited guideline excerpts](docs/images/mcp-inspector-results.png)

---

## Deploy

Three separate pieces, each hosted where it fits: Supabase for the database,
Render for the FastAPI backend, Vercel for the Next.js frontend. None of them
run each other; the backend connects to Supabase over the network exactly
the same way whether it's running on a laptop or on Render.

**Database (Supabase).** Create a project, enable the `vector` extension
(Database → Extensions), leave the Data API disabled — nothing here ever
uses `supabase-js` or the auto-generated REST API, every access path goes
through FastAPI. Two connection strings from Project Settings → Database:
the direct connection for `DATABASE_URL_DIRECT` (Alembic), the transaction
pooler for `DATABASE_URL_POOLED` (the app and the checkpointer). If Alembic
can't resolve the direct host, that's Supabase's direct connection being
IPv6-only by default; use the session pooler connection string instead, or
enable the paid IPv4 add-on.

```bash
uv run alembic upgrade head
uv run python -m api.retrieval.embeddings   # populate guideline_embeddings; local Postgres data does not carry over
```

Run `alembic upgrade head` before deploying a backend that needs a new
migration. Starting a consult fails while its columns or tables are missing.

**Backend (Render).** Build from the repository's `Dockerfile`. Environment
variables: `GROQ_API_KEY`, `VOYAGE_AI_API_KEY`, `DATABASE_URL_POOLED`,
`DATABASE_URL_DIRECT` (only needed if migrations run from the deployed
instance rather than locally), and the four LangSmith variables from
`.env.example` (`LANGSMITH_TRACING`, `LANGSMITH_ENDPOINT`,
`LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`) for the live deploy to trace too.
For the free tier specifically, also set:

| Variable | Purpose |
| --- | --- |
| `RATE_LIMIT_PER_HOUR` | Per-IP cap, counted separately for starting a consult and for deciding one. Unset locally and in the eval harness; set here so an unauthenticated visitor can't run the free-tier Groq/Voyage keys dry |
| `MAX_LIVE_SPECIALTIES` | Caps how many advocates fan out per run, e.g. `3`. Never affects the deterministic auditor, which always runs the full regimen regardless |
| `MAX_LIVE_REVISION_PASSES` | Overrides the mediator's revision budget, e.g. `1` in place of the local default of `2` |

AI usage across all visitors is also capped, by default at 20 runs, 200
provider calls and $0.25 a day, and $3.00 a month. The `AI_*` variables in
`.env.example` change this, and leaving them unset keeps the defaults. See
`docs/decisions/0007-global-ai-usage-budget.md`. To see what has been used:

```bash
uv run python -m api.ai_usage_report
```

Set `KEEP_ALIVE_TOKEN` too, to a random value (`openssl rand -hex 32`).
`POST /keep-alive` refuses every request without it.

Render's free tier sleeps after inactivity; the first request after a sleep
takes 30 to 50 seconds to wake. This is acceptable specifically because only
a live consultation run touches the backend at all — see below.

**Frontend (Vercel).** Set `NEXT_PUBLIC_API_BASE` to the Render URL. Every
page — including the landing page's fixture picker — only calls the backend
once a visitor clicks "run consultation", so a cold Render instance only
ever surfaces as a 30 to 50 second wait on that specific action, not on
first page load. That wait is a real live run, not a placeholder; see
`docs/decisions/0004-no-static-demo-fixture.md` for why there is no
pre-computed result shown instead.

**Keep-alive (Vercel Schedules).** `web/vercel.json` runs a private function
once a day, between 06:00 and 06:15 UTC, which calls `POST /keep-alive` so
Supabase sees database activity. Set `KEEP_ALIVE_TOKEN` in Vercel's production
environment to the same value as on Render. To run it on demand and check the
result, from `web/`:

```bash
vercel schedules invoke supabase-keep-alive
vercel schedules executions list supabase-keep-alive --since 7d
```

See `docs/decisions/0005-daily-keep-alive-schedule.md`.

Once the Render URL is known, `api/main.py`'s CORS `allow_origins` needs the
real Vercel origin added alongside the local dev one.

---

## Fixtures

| Patient | Drugs | Specialties | Planted |
| --- | --- | --- | --- |
| A, moderate | 9 | 3 | 4 findings |
| B, complex | 14 | 5 | Cascade, interaction, renal issue, one undeterminable |
| C, near-clean | 6 | 2 | 1 minor finding |
| D, renal impairment | 2 | 2 | Renal dosing fail, missing anticoagulation (START) |
| E, duplicate sedatives | 4 | 2 | Duplicate benzodiazepine class, TCA after a fall |
| F, antipsychotic and PPI | 2 | 2 | Antipsychotic after a fall, undocumented long-term PPI |
| G, NSAID and reduced renal function | 2 | 2 | NSAID renal risk, cascade to a second antihypertensive |
| H, antiemetic cascade | 2 | 2 | Drug-induced parkinsonism treated as new disease |
| I, clean at scale | 4 | 2 | 0 findings |

Patients C and I exist to prove the system does not over-flag. A tool that
flags everything is as useless as one that flags nothing. Full detail on what
was planted in each and why: `fixtures/README.md`.

---

## Results

Measured over nine fixture cases, `uv run python -m evals.run_eval`. Baseline
is a single Groq call given the whole patient profile and full regimen at
once, no isolation, no deterministic auditor behind it.

| Metric | Single agent | Consilium |
| --- | --- | --- |
| Findings caught (of 26 total) | 21 | 26 |
| Findings missed | 5 | 0 |
| Uncited findings | n/a — the baseline never cites a source | 0 |
| Undetermined correctly flagged | 0 of 1 | 1 of 1 |
| Cost per run (Groq only) | $0.0005 | $0.0018 |

The one undetermined case (patient B, digoxin's renal dosing with no eGFR on
file) is the sharpest single data point here: the single agent does not say
"cannot determine", it simply never mentions digoxin at all. Guessing by
omission is still guessing.

Cost is Groq-only on both sides, at the prices Groq listed when it was
measured. They have risen since, so a run now costs more than the table shows;
`api/ai_pricing.py` has the current ones. Consilium's advocates also call
Voyage for guideline retrieval. The usage budget counts that, but `cost_ledger`
and the trace view do not. The single agent makes no retrieval call at all.
Both ran on free-tier keys, actual spend $0.

Fan-out, concurrent against sequential, patient B (5 specialties, the largest
fixture), measured on a cold cache: 9.7s concurrent against 43.4s
sequential-equivalent, a 4.5x speed-up. Median full-run wall clock across the
nine fixtures (extract through mediation, excluding the sign-off wait,
patient A's cache-accelerated run excluded as an outlier): 10.0s. Single-agent
wall clock was not separately instrumented in this harness.

**Advocate degradation under load, honestly reported:** an early stress test
running all fixtures back to back with a cold cache saw 16 of 21 real
advocate calls fail with a Voyage 429, despite the retry-with-backoff added to
`embed_query` and `complete_json`. Response caching (`GROQ_CACHE_DIR`,
`VOYAGE_CACHE_DIR`) added afterwards, plus a concurrency-limiting semaphore,
sharply reduced repeat-run failures, but a genuinely cold, high-concurrency
burst can still find the free tier's real ceiling. Every finding above still
matches its expected value regardless of any advocate degrading: `audit/`
never calls an LLM and is unaffected, exactly the isolation CLAUDE.md's
architecture promises. What degrades is specialty position colour in the UI,
never a safety finding.

---

## Structure

```
api/
  graph/         LangGraph nodes, state, assembly
  agents/        prompt plus parse, one per type
  audit/         the seven checks, zero LLM calls
  retrieval/     guideline corpus and search
  mcp/           guideline retrieval exposed as an MCP server
  db/            models, migrations, checkpointer
  rate_limit.py  per-IP cap on the live deploy
  ai_budget.py   global cap on AI calls and spend
data/            snapshotted clinical reference data
fixtures/        synthetic patients
evals/           cases and expected findings
web/             Next.js
docs/            design, decisions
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
