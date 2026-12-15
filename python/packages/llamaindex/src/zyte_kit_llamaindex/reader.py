from __future__ import annotations

import contextlib
import logging
from collections.abc import Iterator, Mapping, Sequence
from typing import Any

from llama_index.core.readers.base import BaseReader
from llama_index.core.schema import Document

from zyte_kit import AsyncZyteClient, ExtractResult, ZyteClient, ZyteError

logger = logging.getLogger(__name__)


class ZyteReader(BaseReader):
    """Read web pages into LlamaIndex ``Document`` objects, as Markdown.

    Each document's id is its URL, so running an ingestion pipeline again
    updates a page instead of storing a duplicate.

    >>> docs = ZyteReader().load_data(["https://example.com"])  # doctest: +SKIP

    ``aload_data`` fetches concurrently. A client you pass in is never closed.
    """

    def __init__(
        self,
        *,
        client: ZyteClient | None = None,
        async_client: AsyncZyteClient | None = None,
        extra: Mapping[str, Any] | None = None,
        concurrency: int = 10,
        continue_on_failure: bool = False,
    ) -> None:
        self.client = client
        self.async_client = async_client
        self.extra = dict(extra or {})
        self.concurrency = concurrency
        self.continue_on_failure = continue_on_failure

    def lazy_load_data(self, urls: Sequence[str]) -> Iterator[Document]:
        provided = contextlib.nullcontext(self.client) if self.client else None
        with provided or ZyteClient() as client:
            for url in urls:
                try:
                    yield _to_document(url, client.extract(self._request(url)))
                except ZyteError as error:
                    self._handle(url, error)

    async def aload_data(self, urls: Sequence[str]) -> list[Document]:
        documents = []
        provided = contextlib.nullcontext(self.async_client) if self.async_client else None
        async with provided or AsyncZyteClient() as client:
            requests = (self._request(url) for url in urls)
            async for request, outcome in client.extract_many(
                requests, concurrency=self.concurrency
            ):
                if isinstance(outcome, ExtractResult):
                    documents.append(_to_document(request["url"], outcome))
                else:
                    self._handle(request["url"], outcome)
        return documents

    def _request(self, url: str) -> dict[str, Any]:
        return {**self.extra, "url": url, "markdown": True}

    def _handle(self, url: str, error: ZyteError) -> None:
        if not self.continue_on_failure:
            raise error
        logger.warning("Skipping %s: %s", url, error)


def _to_document(url: str, result: ExtractResult) -> Document:
    # The requested URL, not the API's echo of it, so ids stay stable.
    return Document(
        id_=url,
        text=result.markdown or "",
        metadata={"source": url, "status_code": result.status_code},
    )
