# Claude Code

@AGENTS.md

## Claude-specific notes

- Project skills live in `.claude/skills/`:
  - `change-sdk`: change client behaviour in both SDKs without drift.
  - `add-integration`: add a new package on top of the SDK.
  - `release`: prepare a release of one or more packages.
- `.mcp.json` registers this repo's own MCP server, so you can read web pages
  through it while working here (needs `ZYTE_API_KEY` in your environment).
- `.claude/settings.json` allows the routine check commands and denies
  reading `.env` files.
