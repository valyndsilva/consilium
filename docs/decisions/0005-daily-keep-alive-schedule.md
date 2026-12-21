# Daily keep-alive through a private Vercel schedule

## Context

Supabase pauses a free project after about a week of low database activity.
The GitHub Actions keep-alive prevented that until GitHub disabled its
schedule, which it does in public repositories after 60 days without activity.
The database was later paused and the backend could not start.

## Decision

A Vercel schedule runs a private function once a day. The function calls
`POST /keep-alive` on the backend with a shared token, and the backend reads at
most one row from `consult_records`.

## Why

- **Through FastAPI, not straight to Postgres.** The frontend never holds a
  database connection string. The cost is waking Render once a day.
- **A function target, not a path target.** The function has no public URL.
  The backend endpoint is public, so it checks `KEEP_ALIVE_TOKEN` before
  touching the database and stays closed when the token is unset.
- **No `@vercel/schedules` dependency.** The wrapper only parses request
  headers, and it adds 18 transitive packages to the frontend.
- **No retry.** Vercel does not retry function targets. One missed day is well
  inside the seven day window.

## Limits

Supabase does not publish an exact activity threshold. Its guidance is that a
few database requests a day are typically enough, so one daily query lowers the
risk of a pause and does not guarantee against it. Schedules is also in beta.
The GitHub workflow stays as a second source of activity until the schedule
has a record of successful runs.
