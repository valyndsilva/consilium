# KICKOFF.md

How to start Consilium in Claude Code.

---

## Setup, once

```bash
mkdir consilium && cd consilium
git init
mkdir -p docs/decisions notes
```

File placement:

| File | Location | Committed |
| --- | --- | --- |
| `CLAUDE.md` | root | yes |
| `README.md` | root | yes |
| `.gitignore` | root | yes |
| `PLAN.md` | `docs/` | yes |
| `DESIGN.md` | `docs/` | yes |
| `KICKOFF.md` | `docs/` | yes |

```bash
git add . && git commit -m "add project constitution, plan and design spec"
```

Then open Claude Code in that directory and paste the kickoff prompt below.

`docs/decisions/` holds architecture decision records, written for a reader of
the repository.

---

## Kickoff prompt

Read CLAUDE.md, docs/PLAN.md and docs/DESIGN.md in full before doing anything.
Do not skim them.

We are building Consilium, a multi-agent deprescribing review. You will work
through PLAN.md one phase at a time. Do not scaffold ahead. Do not start a phase
until the previous one meets its acceptance criteria and I confirm it.

Start with phase 0 only. Before writing any code, give me:

1. The full `ConsultState` type definition as Pydantic v2 models, following the
   schema in DESIGN.md. Get this right first, it is the spine and refactoring it
   later is expensive.
2. The list of files you will create for phase 0, one line each on what it holds.
3. Any point where PLAN.md or DESIGN.md is ambiguous, or where you disagree with
   the approach. Ask specifically rather than picking an interpretation silently.

Then stop and wait for my confirmation.

Three things most likely to go wrong, so hold yourself to them:

The Postgres checkpointer must be genuinely resumable. Phase 0 is not done until
I can kill the process mid-run, restart, and continue from the last checkpoint.
Do not use the memory saver as a placeholder, it hides exactly the problem this
phase exists to solve.

Supabase gives two connection strings. The app uses the pooled one, Alembic uses
the direct one. Disable prepared statement caching on the pooled connection or
the checkpointer will fail intermittently in ways that look like nothing.

`verdict` has three states: pass, fail, undetermined. Undetermined carries the
specific missing datum. If you find yourself collapsing it to a boolean, stop and
tell me why.

---

## Per-phase prompt

Phase N is confirmed complete. Move to phase N+1 in PLAN.md.

Give me the plan and the file list first. Flag anything ambiguous, then wait.
Apply the anti-slop rules in CLAUDE.md to everything you write, including commit
messages and docs.

---

## Review prompt

Run at the end of each phase, in a fresh session so the model is not reviewing
its own recent reasoning.

Review the code added in this phase against the anti-slop rules in CLAUDE.md.

Find specifically: comments restating the code, defensive handling of things that
cannot fail, abstractions with one implementation, config nothing reads, dead
code, `Any` without justification, American spellings, em dashes, any LLM call
that has crept into the audit path, any import from `agents/` inside `audit/`,
and any copy that drifts toward recommending treatment rather than flagging for
review.

List what you find with file and line. Do not fix anything yet.

---

---

## What you provide as input

Two separate things, easily confused.

**What you give Claude Code:** the three documents, then decisions when it asks.
The documents do most of the work. Your job during the build is answering the
questions it raises and confirming each phase before the next begins.

You will also need a Groq API key and a Supabase project with both the pooled and
direct connection strings to hand before phase 0.

**What the application takes as input:** a synthetic patient profile. Built in
phase 3, hand-authored rather than generated, so the conflicts are deliberate.

Each fixture patient needs:

- Age, sex, weight
- eGFR with a measurement date, or deliberately absent to exercise the
  undetermined path
- Active conditions
- Recent clinical events: falls, admissions, cognitive concerns
- The regimen: substance, dose, unit, frequency, route, start date, and the
  prescribing specialty for each drug
- Relevant labs, with absent values represented as absent rather than zero

Three patients, documented in `fixtures/README.md` with what was planted in each
and why. Moderate, complex, and near-clean. The near-clean one matters most,
because a system that flags everything is as useless as one that flags nothing.
