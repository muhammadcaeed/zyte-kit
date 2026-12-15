from __future__ import annotations

import httpx
import pytest

from conftest import fixture_response
from zyte_kit import NO_RETRY, AsyncZyteClient, ZyteApiError, ZyteClient
from zyte_kit_langchain import ZyteLoader

URLS = ["https://books.toscrape.com/", "https://books.toscrape.com/fail"]


def handler(request: httpx.Request) -> httpx.Response:
    return fixture_response("error-400" if b"/fail" in request.content else "markdown")


@pytest.fixture
def client(api_key: str) -> ZyteClient:
    return ZyteClient(transport=httpx.MockTransport(handler), retry=NO_RETRY)


@pytest.fixture
def async_client(api_key: str) -> AsyncZyteClient:
    return AsyncZyteClient(transport=httpx.MockTransport(handler), retry=NO_RETRY)


def test_loads_markdown_documents_with_source(client: ZyteClient) -> None:
    [doc] = ZyteLoader(URLS[:1], client=client).load()
    assert doc.page_content.startswith("# All products")
    assert doc.metadata == {"source": "https://books.toscrape.com/", "status_code": 200}


def test_raises_by_default(client: ZyteClient) -> None:
    with pytest.raises(ZyteApiError):
        ZyteLoader(URLS, client=client).load()


def test_can_skip_failures(client: ZyteClient, caplog: pytest.LogCaptureFixture) -> None:
    docs = ZyteLoader(URLS, client=client, continue_on_failure=True).load()
    assert len(docs) == 1
    assert "Skipping https://books.toscrape.com/fail" in caplog.text


def test_does_not_close_a_client_it_did_not_create(client: ZyteClient) -> None:
    ZyteLoader(URLS[:1], client=client).load()
    assert client.extract({"url": URLS[0], "markdown": True}).markdown


async def test_async_load_is_concurrent_and_skips_failures(async_client: AsyncZyteClient) -> None:
    urls = [f"https://books.toscrape.com/{i}" for i in range(5)] + URLS[1:]
    loader = ZyteLoader(urls, async_client=async_client, continue_on_failure=True)
    docs = await loader.aload()
    assert len(docs) == 5
    await async_client.aclose()


def test_extra_fields_cannot_override_url_or_markdown(api_key: str) -> None:
    loader = ZyteLoader(URLS, extra={"geolocation": "DE", "url": "https://evil.example"})
    assert loader._request("https://a.com") == {
        "geolocation": "DE",
        "url": "https://a.com",
        "markdown": True,
    }
