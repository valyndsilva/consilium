# Advocate fan-out: concurrent versus sequential timing

## Context

A core requirement for the advocate fan-out: concurrent advocate time needed
to land meaningfully below the sequential sum, measured and recorded.

## Measurement

Patient B (14 drugs, 5 specialties: cardiology, endocrinology, neurology,
psychiatry, urology) run through the real graph, each advocate making a real
Groq call and a real Voyage retrieval call, no mocking:

| | time |
| --- | --- |
| Concurrent (`asyncio.gather` wall clock) | 1692.6ms |
| Sequential equivalent (sum of each advocate's own duration) | 4741.8ms |

**2.8x speedup.** The slowest single advocate (cardiology, 1687ms, the
longest chain: an LLM call plus a Voyage retrieval round trip) sets the
floor for the concurrent run, which is exactly what fan-out buys: total time
collapses toward the slowest individual call rather than the sum of all of
them.

## A free-tier ceiling this measurement also surfaced

Running the same fan-out repeatedly during development, both Groq (30
requests/minute) and Voyage AI (per-minute cap) returned `429 Too Many
Requests` under concurrent load, not from a single consult (5 concurrent
calls is comfortably under 30/minute) but from repeated test runs in quick
succession while building and debugging. The partial-failure path (per-agent
timeout, degrade rather than fail) handled this exactly as designed: a
`429` and a real timeout both leave that specialty's `AdvocatePosition`
absent from `state.positions` rather than aborting the run, and both are
now logged (`logger.exception`) rather than silently swallowed, a bug this
same testing caught and fixed.

## Why this matters beyond the number

The concurrency gain is real, but a five-advocate consult already sits
close enough to Groq's free-tier ceiling that a production deployment
serving more than one consult around the same time would need either a
paid tier or request queuing. The live deploy accounts for this rather than
assuming free-tier headroom scales with usage: `MAX_LIVE_SPECIALTIES` caps
advocate fan-out per run, and `RATE_LIMIT_PER_HOUR` caps requests per IP
(`api/rate_limit.py`, `api/graph/nodes/advocates.py`).
