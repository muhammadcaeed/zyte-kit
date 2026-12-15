# 0008. Treat the supply chain as part of the product

**Status:** accepted

## Context

An SDK runs inside its users' applications with their credentials. A
compromised dependency, action or release in this repo becomes their problem.

## Decision

- **Lockfiles everywhere**, installed with `--locked` / `--frozen-lockfile`.
- **pnpm `minimumReleaseAge: 1440`**: a new npm version must be a day old
  before it can be installed, which avoids most malicious releases (they are
  usually pulled within hours). **No install scripts** run.
- **GitHub Actions pinned by commit SHA**, with the version in a comment, and
  `contents: read` as the default token permission.
- **Secret scanning** (gitleaks) over full history in CI and before each
  commit; **dependency audits** (`pip-audit`, `pnpm audit`) on every push and
  weekly; **Dependabot** for updates, grouped to keep noise down.
- **Releases are manual** (`workflow_dispatch`) and use trusted publishing
  (OIDC) with provenance on both PyPI and npm: no long-lived registry token
  in the repo. npm allows a trusted publisher only on an existing package, so
  the first npm release uses a short-lived token that is deleted afterwards.
- gitleaks runs as the open-source CLI in a pinned container rather than the
  marketplace action, which needs a license for organisations.

## Consequences

- Dependency updates arrive a day late. Fine for a library.
- Pinned SHAs need Dependabot to stay current; it is configured to do so.
