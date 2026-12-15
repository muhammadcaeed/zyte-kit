# zyte-kit

[![CI](https://github.com/muhammadcaeed/zyte-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/muhammadcaeed/zyte-kit/actions/workflows/ci.yml)
[![Security](https://github.com/muhammadcaeed/zyte-kit/actions/workflows/security.yml/badge.svg)](https://github.com/muhammadcaeed/zyte-kit/actions/workflows/security.yml)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![Node 22+](https://img.shields.io/badge/node-22%2B-green)
![License: MIT](https://img.shields.io/badge/license-MIT-lightgrey)

**Fetch any web page as Markdown, HTML, a screenshot, or structured product
and article data, from Python, Node, your terminal, an AI agent or a data
pipeline.** One client underneath, so retries, timeouts and key handling work
the same everywhere.

```python
from zyte_kit import ZyteClient

with ZyteClient() as client:  # reads ZYTE_API_KEY
    print(client.extract({"url": "https://example.com", "markdown": True}).markdown)
```

```sh
zkit batch urls.txt -o product -c 20 > products.jsonl   # same command from pip or npm
```

```mermaid
flowchart LR
    py[Python] --> sdk[Python SDK]
    node[Node] --> ts[TypeScript SDK]
    term[Terminal] --> cli[zkit CLI]
    agent[Claude, Cursor, agents] --> mcp[MCP server]
    rag[LangChain, LlamaIndex] --> loaders[Loaders]
    wh[Warehouse] --> export[S3 export]
    cli --> sdk & ts
    mcp & loaders & export --> sdk
    sdk & ts -->|retries, timeouts, safe defaults| api[(Zyte API)]
```

> Unofficial. An independent open-source project built on the public
> [Zyte API](https://docs.zyte.com/zyte-api/get-started.html); not affiliated
> with or endorsed by Zyte.

## Packages

| Package | Install | For |
| --- | --- | --- |
| [`zyte-kit`](python/packages/sdk) (Python) | `pip install zyte-kit` | Typed sync + async client, bounded batches |
| [`zyte-kit`](typescript/packages/sdk) (npm) | `npm i zyte-kit` | Zero-dependency Node client, same contract |
| [`zyte-kit-cli`](python/packages/cli) / [npm](typescript/packages/cli) | `pipx install zyte-kit-cli` · `npm i -g zyte-kit-cli` | `zkit extract`, `zkit batch` to JSON Lines |
| [`zyte-kit-mcp`](python/packages/mcp) | `uvx zyte-kit-mcp` | Web access for AI agents, four read-only tools |
| [`zyte-kit-langchain`](python/packages/langchain) | `pip install zyte-kit-langchain` | Pages as Markdown documents for RAG |
| [`zyte-kit-llamaindex`](python/packages/llamaindex) | `pip install zyte-kit-llamaindex` | Reader with URL ids for idempotent ingestion |
| [`zyte-kit-export`](python/packages/export) | `pip install zyte-kit-export` | Gzipped JSON Lines on S3 for Snowflake, BigQuery, Athena |

## Why it is built this way

- **The hard parts live in one place.** Retries, timeouts, auth and errors are
  in the SDKs; every other package is a thin adapter you can read in a minute.
- **Two languages, one behaviour.** Both SDKs and both CLIs are tested against
  the same recorded API responses in [`fixtures/`](fixtures).
- **Safe by default.** The key never reaches logs or errors, URLs are checked
  before sending, MCP output is marked as untrusted, exports never overwrite.
  See [SECURITY.md](SECURITY.md).
- **Small on purpose.** One runtime dependency in Python (`httpx`), none in
  Node. Each choice is written down in [design decisions](docs/adr/index.md).

## Documentation

The [docs site](https://muhammadcaeed.github.io/zyte-kit/) has diagrams,
tabbed Python and TypeScript examples, and search. To run it locally:

```sh
uv run --project python --only-group docs mkdocs serve   # http://127.0.0.1:8000
```

Start with [Getting started](docs/getting-started.md) or
[Architecture](docs/architecture.md).

## Develop

```sh
cd python && uv sync --all-packages && uv run pytest        # ruff, mypy: see AGENTS.md
cd typescript && pnpm install && pnpm check                 # lint, format, build, types, tests
```

[AGENTS.md](AGENTS.md) has the conventions for people and coding agents alike;
[CLAUDE.md](CLAUDE.md) and [`.claude/skills`](.claude/skills) add project skills
for Claude Code. Contributions: [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
