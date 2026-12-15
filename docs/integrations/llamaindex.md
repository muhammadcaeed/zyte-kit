# LlamaIndex

`zyte-kit-llamaindex` provides `ZyteReader`, which reads pages as Markdown
documents whose id is the page URL.

```python
from llama_index.core import VectorStoreIndex
from zyte_kit_llamaindex import ZyteReader

docs = ZyteReader().load_data(["https://example.com/docs/a"])
index = VectorStoreIndex.from_documents(docs)
```

```mermaid
flowchart LR
    urls[URLs] --> reader[ZyteReader] --> docs["Documents<br/>id = URL"] --> pipe[IngestionPipeline<br/>with docstore] --> idx[(Index)]
    pipe -. same id on rerun .-> upd[update, not duplicate]
```

**Why the URL is the document id:** LlamaIndex ingestion pipelines with a
docstore use the id to decide insert or update. With a stable id, re-reading a
site refreshes changed pages instead of storing a second copy.

`aload_data` fetches concurrently (`concurrency`, default 10). Options match
the [LangChain loader](langchain.md).
