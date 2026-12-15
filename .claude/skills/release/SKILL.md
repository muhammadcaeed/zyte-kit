---
name: release
description: Prepare a release of one or more zyte-kit packages to PyPI or npm. Use when asked to cut, prepare or publish a release. Never publishes by itself.
---

# Prepare a release

Publishing is a manual step taken by a maintainer through the `Release`
workflow. This skill prepares everything up to that point and stops.

1. Confirm `main` is green in CI and `Security`.
2. **npm packages**: run `pnpm changeset version` in `typescript/`. Review the
   generated version bumps and `CHANGELOG.md` entries. Make sure
   `VERSION` in `typescript/packages/sdk/src/client.ts` matches the SDK's new
   `package.json` version (a test enforces this).
3. **Python packages**: bump `version` in the package's `pyproject.toml`,
   move "Unreleased" entries in its `CHANGELOG.md` under the new version, and
   if the SDK's minor version changed, update the `zyte-kit>=x,<y` range in
   every dependent package. Run `uv lock`.
4. Run every check (see AGENTS.md). Build locally to catch packaging errors:
   `uv build --package <name>` and `pnpm build`.
5. Commit as `chore(release): <package> <version>` and open a pull request.
6. **Stop.** Tell the maintainer which packages and versions are ready, and
   that they publish by running the `Release` workflow. Never run it, push
   tags, or call a publish command yourself.
