# Owner tokens for consultations

## Context

The API had no access control. `GET /consults` returned every visitor's
consultations, and any id could be read, approved, undone or deleted by
anyone. Each open results stream also resumed an unfinished run for itself, so
one consultation watched from five tabs repeated its model calls six times.

## Decision

Starting a consultation stays public and returns a random 256-bit owner token.
The browser keeps it in local storage and sends it as a bearer token. The
backend stores only its SHA-256 hash, on `consult_records`. Every other
consultation route requires the token and reaches only the records it owns.

One browser keeps one token, so its history still lists all of its own runs. A
consultation belonging to someone else gets the same 404 as one that does not
exist.

Within a process, only one run per consultation is in progress at a time.
Other streams follow its checkpoints instead of resuming it again.

## Why

- **Not user accounts.** The demo has no identities to manage, only
  consultations that should stay with whoever started them.
- **Not cookies.** The frontend and backend are on different sites, so the
  cookie would be a third-party one, which browsers block. A header also means
  another site cannot make a visitor's browser act for them.
- **Not the consult id.** Ids appear in URLs, screenshots and logs.
- **`fetch`, not `EventSource`, for the stream.** `EventSource` cannot send a
  header, and a token in the URL would end up in access logs.
- **`CF-Connecting-IP`, not `X-Forwarded-For`, for the rate limit.** The first
  forwarded address can be written by the caller.

## Limits

- A consultation link opens only in the browser that started it. Clearing site
  data loses access for good; there is no recovery and no administrator role.
- Rows created before this change have no owner and are unreachable through
  the API. Removing them needs direct database access.
- A script running on the page could read the token from local storage.
- The rate limit and the run guard are in memory, which holds for one instance.
