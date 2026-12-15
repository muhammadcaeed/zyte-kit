# Changesets

Every change that affects a published npm package adds a changeset:

```sh
pnpm changeset
```

Pick the packages, the bump (patch, minor, major) and write one line for the
changelog. Releases collect these into `CHANGELOG.md` and version bumps.
