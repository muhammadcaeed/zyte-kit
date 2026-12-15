# 0001. One repo, two toolchains, shared fixtures

**Status:** accepted

## Context

The toolkit has eight packages in two languages. They must behave the same:
the same retries, the same errors, the same CLI output. Separate repos make
that hard to see and easy to break.

## Decision

- One repository. `python/` is a [uv](https://docs.astral.sh/uv/) workspace,
  `typescript/` a pnpm workspace. Each package keeps its own version, changelog
  and release, so users install only what they need.
- Each toolchain uses its own native tools (uv, ruff, mypy, pytest; pnpm,
  ESLint, tsc, Vitest). No cross-language build system.
- Recorded API responses live once, in `fixtures/responses/`, and both test
  suites read them.

## Consequences

- One pull request can change both SDKs and prove they still agree.
- CI runs both toolchains on every push, which costs a few minutes more.
- Contributors need both toolchains only if they touch both sides.
