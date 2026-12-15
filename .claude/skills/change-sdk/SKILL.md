---
name: change-sdk
description: Change how the Zyte API client behaves (requests, retries, errors, results, batching) in both the Python and TypeScript SDKs without the two drifting apart. Use for any edit under python/packages/sdk or typescript/packages/sdk.
---

# Change SDK behaviour in both languages

The Python and TypeScript SDKs share one contract. A change to one is a
change to both, in the same commit series.

1. **Start from a fixture.** If the change involves an API response shape,
   add or edit a file in `fixtures/responses/` (no real data, no keys) and
   list it in `fixtures/README.md`.
2. **Write the failing tests first, in both suites**:
   `python/packages/sdk/tests/` and `typescript/packages/sdk/test/`.
   Use the same scenario names so reviewers can compare them side by side.
3. **Implement in the matching files**:

   | Concern | Python | TypeScript |
   | --- | --- | --- |
   | Retry decisions | `_retry.py` | `retry.ts` |
   | Error types | `_errors.py` | `errors.ts` |
   | Input checks | `_validation.py` | `validation.ts` |
   | Typed accessors | `_result.py` | `result.ts` |
   | HTTP loop, batching | `_client.py` | `client.ts` |

4. **Keep the rules in AGENTS.md**: no key in logs or errors, URLs logged by
   host only, no new runtime dependency without an ADR.
5. **Run both checks**: `uv run pytest packages/sdk && uv run mypy packages`
   in `python/`, `pnpm check` in `typescript/`.
6. If the behaviour is user-visible, update `docs/` and add a changeset
   (`pnpm changeset`) plus a line in the Python package's `CHANGELOG.md`.
