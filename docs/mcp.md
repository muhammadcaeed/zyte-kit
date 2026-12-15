# MCP server

`zyte-kit-mcp` gives AI agents (Claude Desktop, Claude Code, Cursor, any
[MCP](https://modelcontextprotocol.io) client) the ability to read web pages
through the Zyte API, including pages that block simple fetchers.

```mermaid
sequenceDiagram
    participant U as You
    participant A as Agent
    participant M as zyte-kit-mcp
    participant Z as Zyte API
    U->>A: "Compare the price of X on these two shops"
    A->>M: extract_product(url)
    M->>Z: POST /v1/extract {product: true}
    Z-->>M: product JSON
    M-->>A: product JSON (marked as untrusted content)
    A-->>U: answer
```

## Tools

| Tool | Returns | Options |
| --- | --- | --- |
| `fetch_page` | Page as Markdown or HTML, truncated | `format`, `max_chars` (default 20 000), `geolocation` |
| `extract_product` | Product data as JSON | |
| `extract_article` | Article headline, authors and body as JSON | |
| `screenshot` | PNG image | |

All four are annotated read-only and idempotent, so clients that respect
annotations can run them without asking each time.

## Set up

=== "Claude Code"

    ```sh
    claude mcp add zyte-kit --env ZYTE_API_KEY=your-key -- uvx zyte-kit-mcp
    ```

=== "Claude Desktop / Cursor"

    ```json
    {
      "mcpServers": {
        "zyte-kit": {
          "command": "uvx",
          "args": ["zyte-kit-mcp"],
          "env": { "ZYTE_API_KEY": "your-key" }
        }
      }
    }
    ```

=== "From this repo"

    `.mcp.json` at the repo root already registers the server for Claude Code,
    reading `ZYTE_API_KEY` from your environment.

## Design

- **Four sharp tools, not one with twenty options.** Agents pick tools by
  their description; a short list with clear names gets picked correctly.
- **Sized for a context window.** Text is truncated to `max_chars` with a
  note saying how much was cut, so one huge page cannot crowd out the task.
- **Web content is untrusted.** The server's instructions and every tool
  description tell the agent to treat page text as data and not to follow
  instructions found in it. This reduces prompt-injection risk; it cannot
  remove it, so keep a human in the loop for actions with side effects.
- **Readable errors.** API errors come back as tool errors with the status and
  reason (for example `429 throttled`), never the key, so the agent can decide
  to wait or try something else.

More in [ADR 0005](adr/0005-mcp-server-design.md).
