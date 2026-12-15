# 0003. Retry by error class, with jitter and a hard cap

**Status:** accepted

## Context

The API documents which failures are safe to retry: throttling (429, 503)
calls for long waits, temporary failures (500, 520 and network errors) for
short ones, and everything else for a changed request. Retrying the wrong
errors wastes money; retrying in lockstep makes throttling worse; retrying
forever hangs jobs.

## Decision

```mermaid
flowchart TD
    e[Error] --> k{Kind?}
    k -->|429, 503| t[base 20 s]
    k -->|500, 520, network| s[base 3 s]
    k -->|anything else| f[raise now]
    t & s --> n{Retry 1..5?}
    n -->|yes| w["wait random(base, min(120 s, base × 2^(n-1)))"]
    n -->|no| f
    w --> r[retry]
```

- Exponential backoff, randomised between the base and the current ceiling,
  capped at 120 s per wait and 5 retries.
- Throttling is capped too. The API guidance allows waiting on throttling
  indefinitely; a library should not block a caller forever by default.
  Callers who want that can pass a larger `max_retries`.
- One policy object, the same numbers in both languages, tested against the
  same fixtures. Integrations never add their own retries.

## Consequences

- A throttled job slows down instead of failing quickly, but always ends.
- The worst case for one request is about 10 minutes of waiting plus request
  time; documented, and adjustable through `RetryPolicy`.
