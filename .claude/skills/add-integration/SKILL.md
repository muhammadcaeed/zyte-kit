---
name: add-integration
description: Add a new integration package (a framework adapter, a data destination, an agent tool) on top of the zyte-kit SDK. Use when asked to support a new framework, platform or storage target.
---

# Add an integration

An integration is a thin adapter: it turns the user's framework concepts into
`extract` / `extract_many` calls and back. It never re-implements HTTP,
retries or auth.

1. **Check it is needed.** Can the user get there with the MCP server
   (agent frameworks with MCP adapters) or the export package (any warehouse
   that loads JSON Lines from object storage)? If so, document that path in
   `docs/` instead of adding a package.
2. **Create the package** under `python/packages/<name>/` with the same layout
   as `langchain/`: `pyproject.toml` (depend on `zyte-kit>=0.1,<0.2` and the
   framework's *core* package only), `src/zyte_kit_<name>/`, `py.typed`,
   `tests/`, `README.md`, `CHANGELOG.md`. Add it to `[tool.uv.sources]`, the
   `dev` group and `mypy_path` in `python/pyproject.toml`, and to the release
   workflow's package list.
3. **Follow the existing patterns**:
   - Accept an optional client; never close a client you did not create.
   - Fail loudly by default; offer `continue_on_failure` where partial
     results make sense.
   - Use `extract_many` for anything that handles more than one URL.
4. **Test with fixtures** through `httpx.MockTransport`; reuse
   `conftest.py` helpers. Cover success, an API error, and failure handling.
5. **Document**: a README whose first screen shows install, a five-line
   example and a diagram; a page in `docs/integrations/`; an ADR if the
   design has a trade-off worth explaining.
6. Run `uv run ruff check . && uv run mypy packages && uv run pytest`.
