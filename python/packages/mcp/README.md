# zyte-kit-mcp

Give Claude, Cursor or any [MCP](https://modelcontextprotocol.io) agent the
ability to read real web pages, including ones that block simple fetchers,
through the [Zyte API](https://docs.zyte.com/zyte-api/get-started.html).

```sh
claude mcp add zyte-kit --env ZYTE_API_KEY=your-key -- uvx zyte-kit-mcp
```

```json
{ "mcpServers": { "zyte-kit": { "command": "uvx", "args": ["zyte-kit-mcp"],
  "env": { "ZYTE_API_KEY": "your-key" } } } }
```

| Tool | Returns |
| --- | --- |
| `fetch_page` | Page as Markdown or HTML, truncated to `max_chars` |
| `extract_product` | Product name, price, availability ... as JSON |
| `extract_article` | Headline, authors, body as JSON |
| `screenshot` | PNG image |

- All tools are **read-only** and annotated so.
- Page content is **marked untrusted** in every description, to reduce
  prompt-injection risk.
- Output is **bounded**, errors are **readable** ("429 throttled"), the key is
  never echoed.

[Full documentation](https://github.com/muhammadcaeed/zyte-kit/blob/main/docs/mcp.md) · Unofficial; not affiliated with Zyte.
