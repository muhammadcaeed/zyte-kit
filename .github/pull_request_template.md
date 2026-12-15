## What changes for a user

<!-- One or two sentences. Before / after if behaviour changes. -->

## Checklist

- [ ] Tests cover the change (fixtures in `fixtures/` if the API shape is involved)
- [ ] Python: `uv run ruff check . && uv run mypy packages && uv run pytest`
- [ ] TypeScript: `pnpm check`
- [ ] A changeset (`pnpm changeset`) or a Python `CHANGELOG.md` entry for published packages
- [ ] Docs or an ADR updated if a design decision changed
