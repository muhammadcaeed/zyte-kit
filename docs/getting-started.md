# Getting started

## 1. Get an API key

Sign up for the [Zyte API](https://docs.zyte.com/zyte-api/get-started.html)
and copy your key. Every package reads it from one environment variable:

```sh
export ZYTE_API_KEY=your-key   # or put it in a git-ignored .env file
```

!!! tip
    No package has an `--api-key` flag, on purpose: flags end up in shell
    history and process listings.

## 2. Install what you need

=== "Python"

    ```sh
    pip install zyte-kit            # the client
    pipx install zyte-kit-cli       # the zkit command
    ```

=== "TypeScript"

    ```sh
    npm install zyte-kit            # the client (Node 22+)
    npm install -g zyte-kit-cli     # the zkit command
    ```

## 3. Fetch a page

=== "Python"

    ```python
    from zyte_kit import ZyteClient

    with ZyteClient() as client:
        page = client.extract({"url": "https://books.toscrape.com", "markdown": True})
        print(page.status_code, (page.markdown or "")[:200])
    ```

=== "TypeScript"

    ```ts
    import { ZyteClient } from "zyte-kit";

    const client = new ZyteClient();
    const page = await client.extract({ url: "https://books.toscrape.com", markdown: true });
    console.log(page.statusCode, page.markdown?.slice(0, 200));
    ```

=== "Terminal"

    ```sh
    zkit extract https://books.toscrape.com
    ```

The request is a plain [Zyte API request body](https://docs.zyte.com/zyte-api/usage/reference.html).
Anything the API accepts, the client accepts: `browserHtml`, `screenshot`,
`product`, `geolocation`, `actions` and so on.

## 4. Fetch many pages

=== "Python"

    ```python
    import asyncio
    from zyte_kit import AsyncZyteClient, ExtractResult

    async def main() -> None:
        urls = ["https://example.com/a", "https://example.com/b"]
        async with AsyncZyteClient() as client:
            requests = ({"url": u, "product": True} for u in urls)
            async for request, outcome in client.extract_many(requests, concurrency=10):
                if isinstance(outcome, ExtractResult):
                    print(request["url"], outcome.product)
                else:
                    print(request["url"], "failed:", outcome)

    asyncio.run(main())
    ```

=== "TypeScript"

    ```ts
    const urls = ["https://example.com/a", "https://example.com/b"];
    const requests = urls.map((url) => ({ url, product: true }));
    for await (const outcome of client.extractMany(requests, { concurrency: 10 })) {
      if (outcome.ok) console.log(outcome.request.url, outcome.result.product);
      else console.error(outcome.request.url, "failed:", outcome.error.message);
    }
    ```

=== "Terminal"

    ```sh
    zkit batch urls.txt -o product -c 10 > products.jsonl
    ```

One failed page never stops a batch; it comes back as a failed outcome.

## Next

- Give an AI agent web access: [MCP server](mcp.md).
- Feed a RAG pipeline: [LangChain](integrations/langchain.md) or [LlamaIndex](integrations/llamaindex.md).
- Land data in a warehouse: [Data export](export.md).
