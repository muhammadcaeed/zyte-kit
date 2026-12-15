from __future__ import annotations

import base64
import logging
from collections.abc import Callable

import httpx
import pytest

from conftest import FAKE_KEY, fixture_response
from zyte_kit import (
    API_URL,
    NO_RETRY,
    InvalidRequestError,
    RetryPolicy,
    ZyteApiError,
    ZyteClient,
    ZyteError,
    ZyteTransportError,
)

INSTANT_RETRY = RetryPolicy(max_retries=3, throttle_base_delay=0, error_base_delay=0)
Handler = Callable[[httpx.Request], httpx.Response]


def client_with(handler: Handler, retry: RetryPolicy = NO_RETRY) -> ZyteClient:
    return ZyteClient(transport=httpx.MockTransport(handler), retry=retry)


def respond_in_order(*responses: str) -> tuple[Handler, list[httpx.Request]]:
    """Answer each call with the next named fixture and record the requests."""
    seen: list[httpx.Request] = []
    queue = list(responses)

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return fixture_response(queue.pop(0))

    return handler, seen


class TestConfiguration:
    def test_reads_key_from_environment(self, api_key: str) -> None:
        handler, seen = respond_in_order("markdown")
        client_with(handler).extract({"url": "https://books.toscrape.com/", "markdown": True})
        expected = "Basic " + base64.b64encode(f"{api_key}:".encode()).decode()
        assert seen[0].headers["Authorization"] == expected

    def test_missing_key_fails_fast(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("ZYTE_API_KEY", raising=False)
        with pytest.raises(ZyteError, match="ZYTE_API_KEY"):
            ZyteClient()

    def test_blank_key_counts_as_missing(self) -> None:
        with pytest.raises(ZyteError):
            ZyteClient(api_key="   ")

    def test_repr_never_shows_key(self, api_key: str) -> None:
        assert api_key not in repr(ZyteClient())

    @pytest.mark.parametrize("endpoint", ["http://api.example.com/v1/extract", "ftp://x"])
    def test_refuses_endpoint_without_tls(self, api_key: str, endpoint: str) -> None:
        with pytest.raises(InvalidRequestError, match="https"):
            ZyteClient(endpoint=endpoint)

    def test_allows_plain_http_for_localhost(self, api_key: str) -> None:
        ZyteClient(endpoint="http://localhost:8080/v1/extract").close()


class TestExtract:
    def test_posts_request_body_unchanged(self, api_key: str) -> None:
        handler, seen = respond_in_order("markdown")
        request = {"url": "https://books.toscrape.com/", "markdown": True, "geolocation": "DE"}
        client_with(handler).extract(request)
        assert str(seen[0].url) == API_URL
        assert seen[0].read() == httpx.Request("POST", API_URL, json=request).read()
        assert seen[0].headers["User-Agent"].startswith("zyte-kit-python/")

    def test_typed_accessors(self, api_key: str) -> None:
        handler, _ = respond_in_order("markdown", "http-body", "screenshot", "product")
        client = client_with(handler)
        url = "https://books.toscrape.com/"

        assert client.extract({"url": url, "markdown": True}).markdown.startswith("# All")  # type: ignore[union-attr]
        assert client.extract({"url": url, "httpResponseBody": True}).http_response_body == (
            b"<html><body><h1>Hello</h1></body></html>"
        )
        screenshot = client.extract({"url": url, "screenshot": True}).screenshot
        assert screenshot is not None
        assert screenshot.startswith(b"\x89PNG")
        product = client.extract({"url": url, "product": True})
        assert product.product is not None
        assert product.product["name"] == "A Light in the Attic"
        assert product.status_code == 200
        assert product.browser_html is None

    @pytest.mark.parametrize(
        "url",
        [
            "",
            "books.toscrape.com",
            "ftp://books.toscrape.com/",
            "https://",
            "https://user:secret@books.toscrape.com/",
            "https://example.com/" + "a" * 8192,
            None,
        ],
    )
    def test_rejects_bad_urls_without_calling_api(self, api_key: str, url: object) -> None:
        handler, seen = respond_in_order()
        with pytest.raises(InvalidRequestError):
            client_with(handler).extract({"url": url, "markdown": True})
        assert seen == []


class TestErrors:
    @pytest.mark.parametrize(("name", "status"), [("error-400", 400), ("error-401", 401)])
    def test_client_errors_are_not_retried(self, api_key: str, name: str, status: int) -> None:
        handler, seen = respond_in_order(name)
        with pytest.raises(ZyteApiError) as caught:
            client_with(handler, INSTANT_RETRY).extract({"url": "https://example.com"})
        assert caught.value.status == status
        assert not caught.value.retryable
        assert len(seen) == 1

    def test_error_exposes_api_fields(self, api_key: str) -> None:
        handler, _ = respond_in_order("error-429")
        with pytest.raises(ZyteApiError) as caught:
            client_with(handler).extract({"url": "https://example.com"})
        assert caught.value.type == "/limits/over-user-limit"
        assert caught.value.throttled

    def test_retries_throttling_then_succeeds(self, api_key: str) -> None:
        handler, seen = respond_in_order("error-429", "error-520", "markdown")
        result = client_with(handler, INSTANT_RETRY).extract({"url": "https://example.com"})
        assert result.markdown is not None
        assert len(seen) == 3

    def test_gives_up_after_max_retries(self, api_key: str) -> None:
        handler, seen = respond_in_order(*["error-520"] * 10)
        with pytest.raises(ZyteApiError):
            client_with(handler, INSTANT_RETRY).extract({"url": "https://example.com"})
        assert len(seen) == INSTANT_RETRY.max_retries + 1

    def test_network_errors_become_transport_errors(self, api_key: str) -> None:
        calls = 0

        def handler(request: httpx.Request) -> httpx.Response:
            nonlocal calls
            calls += 1
            raise httpx.ConnectError("connection refused", request=request)

        with pytest.raises(ZyteTransportError, match="ConnectError"):
            client_with(handler, INSTANT_RETRY).extract({"url": "https://example.com"})
        assert calls == INSTANT_RETRY.max_retries + 1

    def test_non_json_error_body_is_handled(self, api_key: str) -> None:
        client = client_with(lambda _: httpx.Response(502, text="<html>Bad gateway</html>"))
        with pytest.raises(ZyteApiError) as caught:
            client.extract({"url": "https://example.com"})
        assert caught.value.status == 502
        assert caught.value.title == "Unexpected response"

    def test_key_never_reaches_logs_or_errors(
        self, api_key: str, caplog: pytest.LogCaptureFixture
    ) -> None:
        caplog.set_level(logging.DEBUG)
        handler, _ = respond_in_order("error-429", "error-401")
        with pytest.raises(ZyteApiError) as caught:
            client_with(handler, INSTANT_RETRY).extract(
                {"url": "https://example.com/page?token=private"}
            )
        assert FAKE_KEY not in caplog.text
        assert FAKE_KEY not in str(caught.value)
        assert "token=private" not in caplog.text
