# PLAN.md

Build order for Consilium. Phases are sequential. Do not begin a phase until the
previous one meets its acceptance criteria.

Phases 0 to 5 are the project. If work stops after phase 5 the system is still
complete and useful. Phases 6 to 8 are enhancement. Building them in parallel
produces three half-working things, which is worse than one finished one.

---

## Phase 0: skeleton

Goal: a graph that runs end to end with dummy nodes, persisting state.

- `uv` project, Python 3.12, FastAPI with a health endpoint
- Postgres via Docker Compose, pgvector extension enabled
- `ConsultState` and all typed sub-models in `graph/state.py`
- LangGraph with three dummy nodes wired: extract, review, done
- Postgres checkpointer configured, not the memory saver
- `POST /consults` starts a run, `GET /consults/{id}/stream` streams node events
  over server-sent events
- Next.js app consuming the stream and printing raw events

**Also in this phase, a small frontend slice:** the regimen table and the diff
component only, rendered against a hand-authored five-drug sample. This is the
signature element in DESIGN.md, so it is worth getting right early, and it
validates the parts of `ConsultState` most likely to be wrong. Do not build
findings, the ledger or the full screens yet, there is no real output to render.

Point the SSE consumer at a mock event source replaying a canned sequence with
delays, so the streaming path is exercised before real nodes exist.

**Acceptance:** kill the API process mid-run, restart, resume from the last
checkpoint. If this does not work, nothing later will. The regimen table renders
from the sample with no hardcoded display data.

---

## Phase 1: clinical reference data

Goal: the deterministic layer has real data to check against. Do this before any
agent work, because everything downstream depends on the data being trustworthy.

- `scripts/fetch_reference.py` pulling from openFDA, committed output in `data/`
- Interaction pairs with severity grading
- Renal dose thresholds by substance
- Anticholinergic burden scale, published values
- STOPP/START criteria transcribed as typed predicates, not prose
- Therapeutic class taxonomy for duplicate detection
- Known prescribing cascade pairs
- Every entry carries a source citation field. No uncited data enters `data/`.

**Acceptance:** loadable, typed, cited, and a written note on coverage limits.
Being explicit about what the dataset does not cover is part of the deliverable.

---

## Phase 2: the auditor

The differentiator. Spend the most time here. Still no agents.

- All seven checks implemented as pure functions over a typed regimen
- Each returns structured `Finding` objects: rule id, verdict, severity,
  affected drugs, evidence, source citation, human message
- `verdict` has three states: pass, fail, undetermined. `severity` is high,
  moderate or low, and is None when the verdict is not fail. They are separate
  axes, not one scale.
- `undetermined` verdicts name the specific missing datum
- `findings` carries only fail and undetermined. `audit_log` separately records
  every check that ran, its scope, findings raised and duration. A clinician
  needs to know which checks executed, not only which failed.
- Unit tests per check with fixture data, including edge cases and the
  undetermined path
- CLI to run the auditor over a fixture patient and print findings

**Acceptance:** run against a hand-authored patient with deliberately planted
conflicts and catch every one. Run against a clean regimen and produce no
findings, while `audit_log` still shows all seven checks ran. No false positives
on the clean case.

---

## Phase 3: fixture patients

Goal: three synthetic patients with engineered conflicts, the way the demo needs.

- Patient A, moderate: 9 drugs, 3 specialties, 4 planted findings
- Patient B, complex: 14 drugs, 5 specialties, cascade plus interaction plus
  renal issue, one finding undeterminable without a missing lab value
- Patient C, near-clean: 6 drugs, one minor finding. Proves no over-flagging.
- Each documented with what was planted and why, in `fixtures/README.md`

**Acceptance:** the auditor's output on each matches the documented expectation
exactly.

**Also in this phase:** introduce Alembic now that the schema has stopped moving.
Generate one baseline migration covering everything as it stands, and use Alembic
from here on.

---

## Phase 4: indication mapping, advocates

Goal: the agents, with genuine concurrency.

A regimen enters the system through the structured entry form built in phase
5, already typed: no free-text extraction step exists or is planned. The
clinician enters each medication as a row, not a paragraph.

- Indication mapper linking drugs to conditions, flagging drugs with no
  documented indication
- Specialty advocate, one instance per specialty present, instantiated
  dynamically from the regimen rather than hardcoded
- Isolated context per advocate, compact structured objections not prose
- Guideline retrieval as a tool the advocate calls
- `asyncio.gather` fan-out with per-agent timeouts and a partial-failure path
- Measured concurrent versus sequential timing recorded in state

**Acceptance:** concurrent time meaningfully below the sequential sum, number
written into `docs/decisions/`. Force a timeout and confirm the run completes
degraded rather than failing.

---

## Phase 5: mediation, ledger, sign-off gate, regimen entry

- Mediator proposing a reduced regimen, resolving advocate conflicts
- Coverage floor enforced by the auditor, not the mediator
- Trade-off ledger: every proposed change with rationale and which specialty
  position it overrides
- Revision loop capped at two passes, escalate rather than iterate further
- Clinician sign-off interrupt, persisted, resumable
- `POST /consults/{id}/approve` resuming from a separate request
- Report writer producing the clinician-facing output
- The full frontend: all four screens in DESIGN.md, rendered from real auditor
  and mediator output rather than a hand-authored fixture. The SSE consumer
  switches from the phase 0 mock event source to the live stream.
- Regimen entry form: a clinician enters patient demographics and adds,
  edits or removes medication rows directly, styled as the regimen chart
  itself, substance, dose, unit, frequency, route, started, prescriber
  specialty, per row. No free text, no extraction step, no chat box. This
  is the primary way a real regimen enters the system; the three fixtures
  remain for the pre-seeded demo experience and stay available alongside it.
- `POST /consults` accepts the entered patient and regimen, replacing the
  phase 0 placeholder patient it has used until now.
- `ConsultRecord`: the first real SQLAlchemy model, one row per submitted
  consult (id, status, created_at), migrated with Alembic against the
  baseline from phase 3. Needed once entered regimens, not just fixtures,
  have to be listed and looked up outside LangGraph's checkpoint blobs.

**Acceptance:** start a run, hit the gate, close the browser entirely, reopen,
approve, and watch it resume from the exact node. Separately: a clinician can
add, edit and remove medications in the entry form and run a consultation
against their own entered regimen, not only the three fixtures.

---

## Phase 6: measurement

- Eval harness over the three fixture patients plus six more
- Hard assertions: no coverage floor violation, every finding cited, no
  hallucinated drug names
- Single-agent baseline: one agent given the whole profile. Compare findings
  caught, findings missed, and false positives.
- Cost and latency per run, per node
- Results table in the README, including anywhere Consilium performs worse

---

## Phase 7: observability and MCP

- First-party trace view: per-node latency, tokens, cost, retries, revision
  diff. Built as part of the phase 5 frontend: `/consult/[id]/trace`.
- LangSmith tracing through every node
- Clinical reference lookups exposed as an MCP server, consumed by the agents
  through it. Both sides of the protocol, which few portfolio projects have.

---

## Phase 8: deploy

Target cost is zero. The architecture below is designed around that rather than
apologising for it.

- Frontend on Vercel. No pre-computed static result: every consultation,
  including the sample fixtures, is a real live run against the real backend.
  See `docs/decisions/0004-no-static-demo-fixture.md` for why.
- FastAPI containerised, deployed on Render's free tier. It sleeps after
  inactivity and takes 30 to 50 seconds to wake. This is acceptable precisely
  because only the live-run path touches it, and a live run takes that long
  anyway. The button states that the first run wakes the service.
- Supabase Postgres, free tier, paused after 7 days of low activity. Kept
  alive by `.github/workflows/keep-alive.yml`, a scheduled ping against
  `GET /consults` (a real query, unlike `/health`) every 6 days.
- Live runs rate limited by IP, capped at three specialties and one revision
  pass. Built: `api/rate_limit.py`, `MAX_LIVE_SPECIALTIES`,
  `MAX_LIVE_REVISION_PASSES`.
- Keep egress off the backend. Static assets serve from Vercel.
- README walkthrough: regimen entry, sample patient picker, sign-off gate
  (approved and rejected outcomes), regimen diff, findings, and the trace
  view, as screenshots rather than a single GIF — more legible on GitHub,
  same evidence. See the README's Walkthrough section.

---

## Risks

**Scope.** The likeliest failure is building phases 6 to 8 shallowly instead of
phase 2 deeply. The auditor is the project.

**Data quality.** If the reference data is wrong, every finding is wrong. Phase 1
before phase 2 exists for this reason. Cite everything.

**Overreach in framing.** The output must stay a review shortlist. Any copy that
drifts toward recommending treatment undermines the project's credibility and its
safety position at the same time.