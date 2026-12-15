# LangChain

`zyte-kit-langchain` provides `ZyteLoader`, a document loader that returns
each page as Markdown, ready for splitting and embedding.

```python
from zyte_kit_langchain import ZyteLoader

docs = ZyteLoader(["https://example.com/docs/a", "https://example.com/docs/b"]).load()
docs[0].page_content       # Markdown
docs[0].metadata           # {"source": "https://example.com/docs/a", "status_code": 200}
```

```mermaid
flowchart LR
    urls[URLs] --> loader[ZyteLoader] --> docs[Documents<br/>Markdown + metadata] --> split[Text splitter] --> vs[(Vector store)]
```

| Option | Default | |
| --- | --- | --- |
| `extra` | `{}` | More request fields, e.g. `{"geolocation": "US"}` |
| `concurrency` | `10` | Used by `alazy_load` / `aload` |
| `continue_on_failure` | `False` | Log and skip failed pages instead of raising |
| `client`, `async_client` | new client | Share one; a client you pass is never closed |

Why Markdown: headings, lists, tables and links survive; navigation and
boilerplate mostly do not. That gives better chunks than raw HTML.

## Agent tools

For a LangChain agent that browses, use the [MCP server](../mcp.md) with
[`langchain-mcp-adapters`](https://github.com/langchain-ai/langchain-mcp-adapters)
rather than a separate LangChain tool. See
[ADR 0006](../adr/0006-loaders-not-tools.md).
