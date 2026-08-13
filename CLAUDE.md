# CLAUDE.md

Operating rules for this repository. Read before any task. These override default
behaviour and general best-practice instincts.

---

## What Consilium is

A multi-agent deprescribing review. An elderly patient on 14 medications across
five conditions, each drug prescribed by a different specialist who never spoke
to the others. Consilium simulates the meeting they should have had.

Specialty advocate agents defend their own prescriptions in isolated context. A
mediator proposes a reduced regimen. A deterministic auditor checks that regimen
against published clinical data before any human sees it.

Tagline: a drug prescribed to treat the side effect of another drug. Nobody
caught it, because the specialists never compared notes.

Three things must be visibly true to anyone reading the output within sixty
seconds:

1. The system finds conflicts a single reviewer would miss
2. Every finding traces to a specific published criterion, never to model opinion
3. The system says "cannot determine" rather than guessing

When scope is ambiguous, choose the option that makes those clearer.

---

## Safety boundary

Non-negotiable. These are not disclaimers, they are architecture.

**Synthetic patients only.** Never real patient data, never data resembling a
real person. Fixtures are hand-authored or Synthea-generated. State this in the
README and in the UI.

**The output is a review shortlist, not a recommendation.** Consilium surfaces
conflicts for a pharmacist or prescriber to review. It never says "stop this
drug". It says "this drug meets STOPP criterion D5 in a patient with a fall
history, flagged for review" and cites the source.

**Uncertainty is a first-class output.** A missing eGFR means "cannot evaluate
renal dosing, eGFR not present in profile", never an assumed value. The
undetermined bucket is a feature and belongs in the UI with equal weight.

**No LLM produces a verdict.** Agents extract, argue and explain. Code decides.
Every flag in the output was raised by a deterministic check.

**Framing in all copy:** a decision support tool for clinicians, not a patient
facing service. No second person addressed to a patient anywhere in the UI.

---

## Non-negotiable architecture rules

**The auditor is not an agent.** Pure Python, zero LLM calls anywhere in the
audit path. An LLM cannot be trusted to verify what an LLM produced, and in this
domain an unauditable verdict is unusable. If a check cannot be made
deterministic, it is not a check.

**`audit/` may not import from `agents/`.** Enforce in review. That directional
constraint is the spine of the architecture.

**Hard constraints are never negotiated.** Contraindications, interaction
severity thresholds, renal cutoffs and the coverage floor are enforced by the
auditor. Only clinical preference ordering enters negotiation.

**The coverage floor is a safety gate, not a preference.** Every active condition
must still have treatment after reduction. A regimen failing this is rejected,
never presented as a trade-off.

**Advocates hold isolated context.** Each sees its own drugs, the relevant
history, and a compact summary of the proposed regimen. Never the full profile,
never another advocate's reasoning. That isolation is what stops the system
averaging into bland non-advice.

**Guideline evidence is a tool, not an agent.** Retrieval over the guideline
corpus, called by the advocate that needs it.

**State persists at every node.** Postgres checkpointer, not memory. The
clinician sign-off gate must survive a restart and resume from a separate
request hours later.

---

## The seven deterministic checks

These are the technical argument. All pure Python, all cited to a published
source, all runnable without a model.

1. Drug-drug interaction lookup, severity graded
2. Renal dose adjustment against eGFR and published thresholds
3. Anticholinergic burden score, summed against a published scale
4. STOPP/START criteria evaluated as typed predicates
5. Duplicate therapeutic class detection
6. Prescribing cascade matching against published cascade pairs
7. Coverage floor: every active condition still treated after reduction

Each produces a structured `Finding` with rule id, severity, affected drugs,
evidence, source citation and a human-readable message. Never a bare string.

---

## Stack

- Backend: Python 3.12, FastAPI, LangGraph, SQLAlchemy, Pydantic v2
- Package management: `uv` throughout. Never pip, never poetry.
- Database: Supabase Postgres with pgvector. One database, no second vector store.
  Use Supabase as managed Postgres only. Do not use its Auth, Realtime, Storage
  or auto-generated REST API, and never connect the frontend to it directly.
  All access goes through FastAPI.
- Migrations: Alembic, introduced at the end of phase 3 once the schema settles.
  Alembic uses the direct connection string, the app uses the pooled one.
  Disable prepared statement caching on the pooled connection or the checkpointer
  will fail intermittently.
- LLM: Groq for the advocate fan-out. A stronger model for indication mapping,
  mediation and the report.
- Observability: LangSmith tracing through every node, plus a first-party
  trace view (`/consult/[id]/trace`) for per-node latency, tokens and cost.
- Guideline retrieval is also exposed as an MCP server (`api/mcp/`), called
  in-process by advocates and reachable externally at `/mcp`.
- Frontend: Next.js App Router, TypeScript, Tailwind, server components by default
- Clinical data: openFDA, published STOPP/START criteria, published
  anticholinergic burden scale. Snapshotted once into `data/`, committed, never
  fetched at runtime.
- Deploy: Vercel for the frontend, Render for the FastAPI service, Supabase for
  Postgres. Free tiers throughout.

---

## Anti-slop rules

Generated code has recognisable tells. This project is read by people, so they
matter.

### Code

- No comment restates what the line does. Comments explain why, or are deleted.
- No defensive `try/except` around code that cannot fail. No `except Exception: pass`.
- No abstraction with one implementation. No `BaseCheckFactoryProvider`.
- No config option nothing reads. No feature flag nothing toggles.
- No `utils.py`, no `helpers.py`. Name modules after what they contain.
- Delete dead code immediately. Do not comment it out.
- Type hints everywhere. No `Any` without a comment justifying it.
- No `print` or `console.log` in committed code. Use the logger.

### Prose, in code and docs alike

- UK spelling. Optimise, colour, behaviour, cancelled, licence (noun).
- No em dashes. Use commas, colons, or a full stop.
- No "seamlessly", "leverage", "robust", "powerful", "cutting-edge", "delve",
  "in today's fast-paced world", "it's worth noting that".
- No sentence beginning "This isn't just X, it's Y."
- Sentence case for all headings and UI labels. Never Title Case.
- Say the specific thing. "Flags 11 findings across 14 medications, 3 requiring
  data not present in the profile" beats "provides comprehensive analysis".

### README

- Open by stating what the system does and does not do, including the safety
  boundary, before anything else.
- Include measured numbers: findings per fixture patient, concurrent versus
  sequential latency, cost per run, undetermined rate.
- Document the multi-agent design's costs honestly, not only its benefits.

---

## Working method

**Plan before code.** For any task touching more than one file, state the plan,
list the files, and wait for confirmation.

**The phased build (phases 0 to 8) is complete and deployed.** Consilium now
runs in maintenance and extension mode: no more phase gates, but every other
rule in this file still applies, including planning before multi-file changes
and recording non-obvious decisions.

**Vertical slices.** Any new feature ends runnable and demonstrable, not
half-wired.

**Tests where correctness is load-bearing.** All seven check functions get real
unit tests with fixture data including edge cases. Agent prompts get eval
fixtures, not unit tests. Do not test getters.

**Ask rather than assume.** One specific question beats a plausible invention.

**Commit messages** imperative, one line, lower case, no scope prefixes.

---

## Repository layout

```
consilium/
  api/
    routes/            HTTP only, no business logic
    graph/
      nodes/           one file per node
      state.py         ConsultState and all typed models
      graph.py         assembly and edges
    agents/            prompt plus parse, one per agent type
    audit/             the seven checks, zero LLM calls
    retrieval/         guideline corpus, embeddings, search
    mcp/               guideline retrieval exposed as an MCP server
    db/                models, migrations, checkpointer
    rate_limit.py      per-IP cap on the live deploy
  data/                snapshotted clinical reference data, committed
  web/                 Next.js
  fixtures/            synthetic patients
  evals/               fixture cases and expected findings
  docs/                DESIGN.md, decisions/
```

---

## Definition of done for any change

- Runs end to end from clean checkout with documented commands
- Types check clean, lints clean
- No TODO comments left behind
- A note in `docs/decisions/` for any non-obvious choice
