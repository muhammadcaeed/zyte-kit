# zyte-kit-llamaindex

LlamaIndex reader that fetches pages through the
[Zyte API](https://docs.zyte.com/zyte-api/get-started.html) as Markdown. Each
document's id is its URL, so re-running ingestion updates pages instead of
duplicating them.

```sh
pip install zyte-kit-llamaindex
export ZYTE_API_KEY=your-key
```

```python
from llama_index.core import VectorStoreIndex
from zyte_kit_llamaindex import ZyteReader

docs = ZyteReader().load_data(["https://example.com/docs"])
index = VectorStoreIndex.from_documents(docs)
```

- `aload_data` fetches concurrently (`concurrency=10`).
- `continue_on_failure=True` logs and skips pages that fail.
- `extra={"geolocation": "US"}` adds any API request field.

[Full documentation](https://github.com/muhammadcaeed/zyte-kit/blob/main/docs/integrations/llamaindex.md) · Unofficial; not affiliated with Zyte.
