from __future__ import annotations

import contextlib
import logging
from collections.abc import AsyncIterator, Iterator, Mapping, Sequence
from typing import Any

from langchain_core.document_loaders import BaseLoader
from langchain_core.documents import Document

from zyte_kit import AsyncZyteClient, ExtractResult, ZyteClient, ZyteError

logger = logging.getLogger(__name__)


class ZyteLoader(BaseLoader):
    """Load web pages as LangChain ``Document`` objects, one per URL.

    Pages come back as Markdown: headings, lists, tables and absolute links
    survive, boilerplate does not, which suits chunking and embeddings.

    >>> docs = ZyteLoader(["https://example.com"]).load()  # doctest: +SKIP

    ``alazy_load`` fetches concurrently; ``lazy_load`` fetches one at a time.
    Pass your own client to share connections and retry settings; a client
    you pass in is never closed by the loader.
    """

    def __init__(
        self,
        urls: Sequence[str],
        *,
        client: ZyteClient | None = None,
        async_client: AsyncZyteClient | None = None,
        extra: Mapping[str, Any] | None = None,
        concurrency: int = 10,
        continue_on_failure: bool = False,
    ) -> None:
        self.urls = list(urls)
        self.client = client
        self.async_client = async_client
        self.extra = dict(extra or {})
        self.concurrency = concurrency
        self.continue_on_failure = continue_on_failure

    def lazy_load(self) -> Iterator[Document]:
        provided = contextlib.nullcontext(self.client) if self.client else None
        with provided or ZyteClient() as client:
            for url in self.urls:
                try:
                    yield _to_document(url, client.extract(self._request(url)))
                except ZyteError as error:
                    self._handle(url, error)

    async def alazy_load(self) -> AsyncIterator[Document]:
        provided = contextlib.nullcontext(self.async_client) if self.async_client else None
        async with provided or AsyncZyteClient() as client:
            requests = (self._request(url) for url in self.urls)
            async for request, outcome in client.extract_many(
                requests, concurrency=self.concurrency
            ):
                if isinstance(outcome, ExtractResult):
                    yield _to_document(request["url"], outcome)
                else:
                    self._handle(request["url"], outcome)

    def _request(self, url: str) -> dict[str, Any]:
        return {**self.extra, "url": url, "markdown": True}

    def _handle(self, url: str, error: ZyteError) -> None:
        if not self.continue_on_failure:
            raise error
        logger.warning("Skipping %s: %s", url, error)


def _to_document(url: str, result: ExtractResult) -> Document:
    # The requested URL, not the API's echo of it, so ids stay stable.
    return Document(
        page_content=result.markdown or "",
        metadata={"source": url, "status_code": result.status_code},
    )
