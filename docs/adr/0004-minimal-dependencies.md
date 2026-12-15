# 0004. Standard library first

**Status:** accepted

## Context

Every dependency is code you ship, audit and update. SDKs end up inside other
people's applications, where dependency conflicts are their problem.

## Decision

| Package | Runtime dependencies | Instead of |
| --- | --- | --- |
| Python SDK | `httpx` | `requests` + `aiohttp`: one library for sync and async, with typed timeouts and test transports |
| TypeScript SDK | none | native `fetch`, `AbortSignal.any`, `node:timers/promises` (Node 22+) |
| Both CLIs | the SDK | `argparse`, `node:util` `parseArgs` instead of click/commander |
| Retries | none | about 30 lines, instead of tenacity or p-retry |
| Framework packages | the framework's **core** package only | the full framework |

## Consequences

- Tiny install, few conflicts, small audit surface.
- A little more code here (retry loop, argument parsing). It is short, tested
  and the same in both languages.
- Node 22.12+ is required. Older Node versions are past end of life.
