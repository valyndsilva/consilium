# Global AI usage budget

## Context

The only limits on AI use were per visitor (`RATE_LIMIT_PER_HOUR`, counted by
address and in memory) and per run (`cost_ceiling`, checked before two nodes).
Neither bounds the total: more addresses or a restart meant more spend. The
recorded cost could not be used to bound it either. It left out timeouts,
failed requests and every Voyage call, and undoing or deleting a consultation
removed entries.

## Decision

One budget covers every visitor, instance and worker. It lives in Postgres.

| Setting | Default | Counts |
| --- | --- | --- |
| `AI_RUNS_PER_DAY` | 20 | Consultations started |
| `AI_CALLS_PER_DAY` | 200 | HTTP requests to Groq or Voyage, retries included |
| `AI_USD_PER_DAY` | 0.25 | Spend, including open reservations |
| `AI_USD_PER_MONTH` | 3.00 | The same, over the month |
| `AI_WARNING_PERCENT` | 80 | When a warning is logged, before the one at 100% |

Days and months are UTC calendar periods. They reset at 00:00 UTC because a new
period starts from an empty row; no job has to run.

**Reserve, send, settle.** `provider_call()` in `api/ai_budget.py` wraps each
HTTP request. Before sending, it reserves the most the request could cost: one
input token per byte of the request plus 500, and all 4,096 output tokens a
Groq reply is allowed. If that does not fit, nothing is sent. Afterwards the
reservation is corrected to the usage the provider reports.

**Prices** are in `api/ai_pricing.py` with their source and the date they were
checked. They are list prices. Free plans and Voyage's free allowance are
ignored, so the budget runs ahead of any real bill, never behind it.

## Concurrency

The check and the reservation are one database function, holding row locks on
the day's and the month's totals. A second caller waits, then sees the first
one's usage. The locks are always taken in the same order, so callers cannot
deadlock. A function, rather than a transaction driven from Python, keeps this
to one round trip: the API and the database are on different continents, and
an advocate has 20 seconds in total.

## When something fails

| Event | Effect |
| --- | --- |
| Provider error, 429 or timeout | Full reservation stays counted |
| Process killed during a call | Full reservation stays counted, reported as unsettled |
| Settlement cannot be written | Full reservation stays counted, the answer is still used |
| Database unreachable before a call | No call is made |
| Limit reached before a start | Refused with 503 and code `usage_limit` |
| Limit reached during a run | Run ends as `failed` and is never resumed |
| Limit reached on approval | Refused, the decision stays pending |
| Limit reached after approval, before the report | The decision goes back to pending |
| Rejection | Always possible, it uses no AI |

A run is let in only with room for 20 calls and $0.03, so the last one of the
day can normally finish. That is a check, not a reservation: several runs
started together can still meet the limit part way.

Retries make calls, not runs, the limit most likely to be met first. A run needs
nine calls, but Voyage's free tier refused 15 of 18 requests over two real runs
and each refusal counts, so those runs averaged 15 calls. At that rate 200
calls allow about 13 runs a day.

One advocate refused near the limit degrades the run, like any other advocate
failure. The deterministic checks never use AI and are not affected.

## Why undo and delete refund nothing

The provider has already done the work. `ai_call_entries` is append-only and
holds no consult id, so neither action has anything to change. It also holds no
patient data or prompt text, only model, purpose, tokens and cost.

## Inspecting usage

```bash
uv run python -m api.ai_usage_report
```

It reads the database in `DATABASE_URL_POOLED`. There is no HTTP route for it.
Warnings and refusals are in the service log under `api.ai_budget`.

## Changing a limit

Set the variable on the host and restart. The new value applies at once to
usage already counted that day and month. `0` stops all AI use. Unset means the
default, never unlimited, and a value that is not a number stops the service
from starting. Before raising a limit, check the prices are still current and
update them with the date. A new model needs a price before it can be called.

## Limits

- The numbers are estimates of a bill, not the bill. A hard stop on the
  provider's side is still worth setting if the account moves to a paid plan.
- The budget is shared, so one busy visitor can use up the day for everyone.
  The per-address limit slows that down but does not prevent it.
- The eval harness and the embeddings script use the same budget, in whichever
  database they are pointed at.
