# Contributing

Read [AGENTS.md](AGENTS.md) first: it has the layout, the commands and the
rules every change follows. The short version:

1. Install [uv](https://docs.astral.sh/uv/), Node 22.12+ and pnpm 10.
2. `pre-commit install` once, so formatting, linting and secret scanning run
   before each commit.
3. Write the test first, against a fixture in `fixtures/responses`. Tests
   never call the real API.
4. Run the checks for the side you touched (`uv run pytest`, `pnpm check`).
5. Use [Conventional Commits](https://www.conventionalcommits.org/):
   `feat(python-sdk): ...`, `fix(ts-cli): ...`, `docs: ...`.
6. User-visible change? Add a changeset (`pnpm changeset`) for npm packages,
   or an "Unreleased" line in the Python package's `CHANGELOG.md`.
7. A decision someone could question gets a short ADR in `docs/adr/`.
