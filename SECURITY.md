# Security

## Reporting a vulnerability

Please report security issues privately through
[GitHub private vulnerability reporting](https://github.com/muhammadcaeed/zyte-kit/security/advisories/new),
not in a public issue. Expect a first reply within three working days.

## How the toolkit protects you

```mermaid
flowchart LR
    input[URL and options] -->|validated first| sdk[SDK]
    env[ZYTE_API_KEY] -->|kept only in the auth header| sdk
    sdk -->|HTTPS only| api[(Zyte API)]
    sdk -. logs host only .-> logs[Logs]
    api -->|untrusted content| mcp[MCP tools]
    mcp -->|labelled untrusted, truncated| agent[AI agent]
    sdk --> export[Export]
    export -->|never overwrites, encrypted at rest| s3[(S3)]
```

### API key

- Read from the `ZYTE_API_KEY` environment variable or passed as an argument.
  No package reads it from a file, and the CLIs have no `--api-key` flag, so
  it never lands in shell history or process listings.
- Held only inside the HTTP auth object. `repr()`, `toString()`, logs,
  errors and test output never contain it. The TypeScript client keeps it in a
  private `#field`.
- `.env` is git-ignored, and `.claude/settings.json` denies agents read
  access to `.env` files.

### Requests

- Every URL is checked before anything is sent: `http`/`https` only, a host
  is required, at most 8192 characters, and no `user:password@` part (those
  credentials would be forwarded to a third-party site).
- The API endpoint must be `https`. Plain `http` is accepted only for
  `localhost`, for tests and local mocks.
- Timeouts are on by default (180 s total, 10 s to connect in Python), so a
  stuck connection never hangs a job.
- Retries are capped (5 retries, 120 s longest wait) and only for errors the
  API marks as temporary. A bad request or a rejected key fails at once.
- Logs name the host only. Full URLs can carry tokens in their query string.

### Content from the web

- Page content is untrusted. The MCP server says so in its instructions and
  in every tool description, so the agent treats page text as data, not
  instructions (a defence against prompt injection, not a guarantee).
- MCP tools are read-only and annotated as such. Output is truncated to a
  limit the caller controls, so one huge page cannot flood the context.
- The CLI refuses to write binary output (screenshots, raw bodies) to a
  terminal, and `--save` never overwrites an existing file unless you pass
  `--force`.

### Exports

- Object keys are fixed parts under a validated prefix; `..` and empty
  prefixes are rejected.
- S3 writes use `If-None-Match: *`, so a rerun can never overwrite earlier
  data, and are encrypted at rest (SSE-S3 by default, SSE-KMS with a key id).
- Local exports open files in exclusive-create mode for the same reason.

## Supply chain

| Control | Where |
| --- | --- |
| Lockfiles, installed with `--locked` / `--frozen-lockfile` in CI | `python/uv.lock`, `typescript/pnpm-lock.yaml` |
| npm packages must be at least a day old before install | `minimumReleaseAge` in `pnpm-workspace.yaml` |
| No npm install scripts run | `onlyBuiltDependencies: []` |
| GitHub Actions pinned to commit SHAs | `.github/workflows/` |
| Least-privilege workflow tokens (`contents: read` by default) | every workflow |
| Secret scanning over the full git history | `security.yml` (gitleaks), plus a pre-commit hook |
| Dependency audits on every push and weekly | `pip-audit`, `pnpm audit` |
| Dependabot updates, grouped | `.github/dependabot.yml` |
| Releases are manual, via trusted publishing (OIDC) with provenance on PyPI and npm; no long-lived registry token | `release.yml` |

The TypeScript SDK has no runtime dependencies. The Python SDK has one
(`httpx`).
