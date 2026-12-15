# zyte-kit-langchain

LangChain document loader that fetches pages through the
[Zyte API](https://docs.zyte.com/zyte-api/get-started.html) and returns them as
Markdown, ready to split and embed.

```sh
pip install zyte-kit-langchain
export ZYTE_API_KEY=your-key
```

```python
from zyte_kit_langchain import ZyteLoader

docs = ZyteLoader(["https://example.com/a", "https://example.com/b"]).load()
docs[0].metadata   # {"source": "https://example.com/a", "status_code": 200}
```

- `alazy_load` / `aload` fetch concurrently (`concurrency=10`).
- `continue_on_failure=True` logs and skips pages that fail.
- `extra={"geolocation": "US"}` adds any API request field.
- For agent tools, use [zyte-kit-mcp](https://github.com/muhammadcaeed/zyte-kit/tree/main/python/packages/mcp)
  with `langchain-mcp-adapters`.

[Full documentation](https://github.com/muhammadcaeed/zyte-kit/blob/main/docs/integrations/langchain.md) · Unofficial; not affiliated with Zyte.
