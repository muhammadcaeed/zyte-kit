from __future__ import annotations

import httpx
import pytest

from conftest import fixture_response
from zyte_kit import NO_RETRY, AsyncZyteClient, ZyteApiError, ZyteClient
from zyte_kit_llamaindex import ZyteReader

URLS = ["https://books.toscrape.com/", "https://books.toscrape.com/fail"]


def handler(request: httpx.Request) -> httpx.Response:
    return fixture_response("error-400" if b"/fail" in request.content else "markdown")


@pytest.fixture
def client(api_key: str) -> ZyteClient:
    return ZyteClient(transport=httpx.MockTransport(handler), retry=NO_RETRY)


def test_documents_use_url_as_id(client: ZyteClient) -> None:
    [doc] = ZyteReader(client=client).load_data(URLS[:1])
    assert doc.id_ == "https://books.toscrape.com/"
    assert doc.text.startswith("# All products")
    assert doc.metadata["status_code"] == 200


def test_raises_by_default(client: ZyteClient) -> None:
    with pytest.raises(ZyteApiError):
        ZyteReader(client=client).load_data(URLS)


def test_can_skip_failures(client: ZyteClient) -> None:
    assert len(ZyteReader(client=client, continue_on_failure=True).load_data(URLS)) == 1


async def test_async_load(api_key: str) -> None:
    async with AsyncZyteClient(transport=httpx.MockTransport(handler), retry=NO_RETRY) as client:
        reader = ZyteReader(async_client=client, continue_on_failure=True)
        urls = [f"https://books.toscrape.com/{i}" for i in range(4)] + URLS[1:]
        docs = await reader.aload_data(urls)
    assert sorted(d.id_ for d in docs) == sorted(urls[:4])
