# No pre-computed static demo fixture

## Context

The deploy plan originally called for a pre-computed result shipped as a
static JSON fixture, rendered on the landing page without touching the
backend, so a first-time visitor sees a finished regimen diff instantly
rather than waiting through a real run and a possible 30 to 50 second
Render wake-up.

## Decision

Not building it. Every consultation a visitor runs, including the nine sample
fixture patients, stays a real live run against the real backend: real Groq
calls, real Voyage retrieval, the real deterministic auditor.

## Why

The cold-start wait is an honest cost of the system actually doing the work
it claims to do. A static fixture would make the landing page's first
impression faster at the cost of that first impression being fake, on a
project whose whole premise is that findings are never guessed and always
traced to a real check. A visitor who waits 30 to 50 seconds and then sees a
real run is told the truth about what this system is; a visitor who sees an
instant result that was actually computed once, offline, months earlier, is
not.

If the Render cold-start wait turns out to be a genuine adoption problem in
practice, the better fix is a paid always-on tier or a keep-alive ping, not a
fabricated first result.
