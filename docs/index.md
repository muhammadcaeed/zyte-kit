# zyte-kit

**Fetch any web page as Markdown, HTML, a screenshot or structured product and
article data, from Python, Node, the terminal, an AI agent or a data pipeline.
One client underneath, so retries, timeouts and key handling behave the same
everywhere.**

!!! note "Unofficial"
    zyte-kit is an independent open-source project built on the public
    [Zyte API](https://docs.zyte.com/zyte-api/get-started.html). It is not
    affiliated with or endorsed by Zyte.

```mermaid
flowchart LR
    subgraph you[Where you work]
        py[Python code]
        node[Node code]
        term[Terminal]
        agent[AI agent]
        rag[LangChain / LlamaIndex]
        pipe[Data pipeline]
    end
    subgraph kit[zyte-kit]
        sdk[Python SDK]
        tssdk[TypeScript SDK]
        cli[zkit CLI]
        mcp[MCP server]
        loaders[Loaders]
        export[Export]
    end
    py --> sdk
    node --> tssdk
    term --> cli
    agent --> mcp
    rag --> loaders
    pipe --> export
    cli --> sdk & tssdk
    mcp & loaders & export --> sdk
    sdk & tssdk --> api[(Zyte API)]
```

## Packages

| Package | Install | What it gives you |
| --- | --- | --- |
| [SDK](sdk.md) | `pip install zyte-kit` · `npm i zyte-kit` | Typed client, retries, timeouts, bounded batches |
| [CLI](cli.md) | `pipx install zyte-kit-cli` · `npm i -g zyte-kit-cli` | `zkit extract`, `zkit batch` to JSON Lines |
| [MCP server](mcp.md) | `uvx zyte-kit-mcp` | Four read-only tools for Claude, Cursor and other agents |
| [LangChain](integrations/langchain.md) | `pip install zyte-kit-langchain` | `ZyteLoader`: pages as Markdown documents |
| [LlamaIndex](integrations/llamaindex.md) | `pip install zyte-kit-llamaindex` | `ZyteReader`: idempotent ingestion by URL |
| [Export](export.md) | `pip install zyte-kit-export` | Gzipped JSON Lines on S3, ready for Snowflake, BigQuery, Athena |

## Thirty seconds

=== "Python"

    ```python
    from zyte_kit import ZyteClient

    with ZyteClient() as client:  # reads ZYTE_API_KEY
        page = client.extract({"url": "https://example.com", "markdown": True})
        print(page.markdown)
    ```

=== "TypeScript"

    ```ts
    import { ZyteClient } from "zyte-kit";

    const client = new ZyteClient(); // reads ZYTE_API_KEY
    const page = await client.extract({ url: "https://example.com", markdown: true });
    console.log(page.markdown);
    ```

=== "Terminal"

    ```sh
    zkit extract https://example.com            # Markdown to stdout
    zkit batch urls.txt -o product > out.jsonl  # one JSON line per URL
    ```

## Principles

- **One place for the hard parts.** Retries, timeouts, auth and error types
  live in the SDKs. Everything else is a thin adapter.
- **Same behaviour in both languages**, checked by one shared set of test
  fixtures.
- **Safe by default.** The key never shows up in logs or errors, URLs are
  validated before sending, exports never overwrite. See [Security](security.md).
- **Small.** No feature without a user today. The reasons behind each choice
  are in [Design decisions](adr/index.md).
