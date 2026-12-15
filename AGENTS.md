# Agent guide

Instructions for coding agents (Claude Code, Cursor, Codex, ...) and humans
working in this repository. Read this before changing anything.

## What this is

An unofficial toolkit for the Zyte API, in two toolchains:

| Path | What | Published as |
| --- | --- | --- |
| `python/packages/sdk` | Typed sync + async client | `zyte-kit` (PyPI) |
| `python/packages/cli` | `zkit` command | `zyte-kit-cli` (PyPI) |
| `python/packages/mcp` | MCP server for agents | `zyte-kit-mcp` (PyPI) |
| `python/packages/langchain` | Document loader | `zyte-kit-langchain` (PyPI) |
| `python/packages/llamaindex` | Reader | `zyte-kit-llamaindex` (PyPI) |
| `python/packages/export` | S3 / local JSON Lines export | `zyte-kit-export` (PyPI) |
| `typescript/packages/sdk` | Node client | `zyte-kit` (npm) |
| `typescript/packages/cli` | `zkit` command | `zyte-kit-cli` (npm) |
| `fixtures/responses` | API responses shared by both test suites | |
| `docs/` | MkDocs site, ADRs in `docs/adr/` | |

## Commands

```sh
# Python (from python/)
uv sync --all-packages
uv run ruff check . && uv run ruff format --check .
uv run mypy packages
uv run pytest

# TypeScript (from typescript/)
pnpm install
pnpm check          # lint, format, build, typecheck, test

# Docs (from the repo root)
uv run --project python --only-group docs mkdocs serve
```

Run the checks for the side you touched before saying a change is done.

## Rules

1. **Retries, timeouts, auth and errors live in the SDKs only.** Integrations
   (CLI, MCP, LangChain, LlamaIndex, export) call `extract` / `extract_many`
   and stay thin. If an integration needs HTTP behaviour, change the SDK.
2. **The two SDKs and the two CLIs keep the same contract**: same request
   passthrough, same retry classes, same CLI flags, output and exit codes.
   Change both, and add or update a shared fixture in `fixtures/responses`.
3. **Pass the API schema through.** Requests are Zyte API bodies in camelCase,
   unchanged. Do not re-model the API's fields; add typed *accessors* on the
   result only for fields people use often.
4. **Secrets.** The API key comes from `ZYTE_API_KEY` or an argument, lives
   only inside the HTTP auth object, and never appears in `repr`, logs,
   errors or test output. Log URLs by host only. Never commit `.env`.
5. **Validate at the edge**: URLs are checked before any request is sent.
6. **No speculative code.** No option, abstraction or dependency without a
   caller today. Prefer the standard library (argparse, `node:util`
   parseArgs, native `fetch`).
7. **Tests use fixtures, never the real API.** No test needs a real key.
8. **Small commits**, Conventional Commit messages (`feat(python-sdk): ...`).
9. **A design choice that someone could reasonably question gets an ADR** in
   `docs/adr/`: context, decision, trade-offs, in plain words.
