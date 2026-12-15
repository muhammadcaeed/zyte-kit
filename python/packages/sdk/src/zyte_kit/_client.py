from __future__ import annotations

import asyncio
import logging
import os
import time
from collections.abc import AsyncGenerator, Iterable, Mapping
from importlib.metadata import version
from types import TracebackType
from typing import Any
from urllib.parse import urlsplit

import httpx

from ._errors import ZyteApiError, ZyteError, ZyteTransportError
from ._result import ExtractResult
from ._retry import DEFAULT_RETRY, RetryPolicy
from ._validation import validate_endpoint, validate_request

API_URL = "https://api.zyte.com/v1/extract"
API_KEY_ENV_VAR = "ZYTE_API_KEY"
DEFAULT_TIMEOUT = httpx.Timeout(180.0, connect=10.0)  # browser rendering can be slow

logger = logging.getLogger("zyte_kit")

Request = Mapping[str, Any]
Outcome = tuple[Request, "ExtractResult | ZyteError"]


class _Base:
    """Configuration and response handling shared by the sync and async clients.

    Only the I/O loop differs between the two; everything that decides
    *what* happens lives here, once.
    """

    def __init__(
        self,
        api_key: str | None,
        endpoint: str,
        timeout: httpx.Timeout | float,
        retry: RetryPolicy,
    ) -> None:
        key = (api_key if api_key is not None else os.environ.get(API_KEY_ENV_VAR, "")).strip()
        if not key:
            raise ZyteError(f"No API key: pass api_key=... or set {API_KEY_ENV_VAR}")
        self._endpoint = validate_endpoint(endpoint)
        self._retry = retry
        # The key only ever lives inside the auth object, never in an attribute
        # that repr(), logging or an exception message could pick up.
        self._http_options: dict[str, Any] = {
            "auth": httpx.BasicAuth(key, ""),
            "timeout": timeout,
            "headers": {"User-Agent": f"zyte-kit-python/{version('zyte-kit')}"},
        }

    def __repr__(self) -> str:
        return f"{type(self).__name__}(endpoint={self._endpoint!r})"

    def _next_delay(self, attempt: int, error: ZyteError, url: str) -> float:
        delay = self._retry.delay(attempt, error)
        if delay is None:
            raise error
        # Log the host only: query strings can carry tokens.
        host = urlsplit(url).hostname
        logger.warning("Retrying %s in %.1fs (attempt %d): %s", host, delay, attempt, error)
        return delay

    @staticmethod
    def _to_result(response: httpx.Response) -> ExtractResult:
        try:
            body = response.json()
        except ValueError:
            body = None
        if response.status_code == 200 and isinstance(body, dict):
            return ExtractResult(raw=body)
        raise ZyteApiError.from_body(response.status_code, body)


class ZyteClient(_Base):
    """Synchronous Zyte API client.

    ``extract`` takes a request body exactly as documented by the Zyte API
    (camelCase fields) and returns an ``ExtractResult``::

        with ZyteClient() as client:  # reads ZYTE_API_KEY
            page = client.extract({"url": "https://example.com", "markdown": True})
            print(page.markdown)

    Transient failures are retried according to ``retry``. Anything else
    raises a subclass of ``ZyteError``.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        endpoint: str = API_URL,
        timeout: httpx.Timeout | float = DEFAULT_TIMEOUT,
        retry: RetryPolicy = DEFAULT_RETRY,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        super().__init__(api_key, endpoint, timeout, retry)
        self._http = httpx.Client(transport=transport, **self._http_options)

    def extract(self, request: Request) -> ExtractResult:
        body = validate_request(request)
        attempt = 0
        while True:
            attempt += 1
            try:
                return self._send(body)
            except (ZyteApiError, ZyteTransportError) as error:
                time.sleep(self._next_delay(attempt, error, body["url"]))

    def _send(self, body: dict[str, Any]) -> ExtractResult:
        try:
            response = self._http.post(self._endpoint, json=body)
        except httpx.TransportError as error:
            raise ZyteTransportError(f"{type(error).__name__}: {error}") from error
        return self._to_result(response)

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> ZyteClient:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()


class AsyncZyteClient(_Base):
    """Asynchronous Zyte API client. Same contract as ``ZyteClient``, plus
    ``extract_many`` for bounded-concurrency batches."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        endpoint: str = API_URL,
        timeout: httpx.Timeout | float = DEFAULT_TIMEOUT,
        retry: RetryPolicy = DEFAULT_RETRY,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        super().__init__(api_key, endpoint, timeout, retry)
        self._http = httpx.AsyncClient(transport=transport, **self._http_options)

    async def extract(self, request: Request) -> ExtractResult:
        body = validate_request(request)
        attempt = 0
        while True:
            attempt += 1
            try:
                return await self._send(body)
            except (ZyteApiError, ZyteTransportError) as error:
                await asyncio.sleep(self._next_delay(attempt, error, body["url"]))

    async def _send(self, body: dict[str, Any]) -> ExtractResult:
        try:
            response = await self._http.post(self._endpoint, json=body)
        except httpx.TransportError as error:
            raise ZyteTransportError(f"{type(error).__name__}: {error}") from error
        return self._to_result(response)

    async def extract_many(
        self, requests: Iterable[Request], *, concurrency: int = 10
    ) -> AsyncGenerator[Outcome, None]:
        """Run many requests with at most ``concurrency`` in flight.

        Yields ``(request, result_or_error)`` in completion order. One failed
        request never stops the batch; errors are yielded, not raised.
        Requests are pulled lazily, so a large input does not sit in memory.
        """
        if concurrency < 1:
            raise ValueError("concurrency must be at least 1")

        async def run(request: Request) -> Outcome:
            try:
                return request, await self.extract(request)
            except ZyteError as error:
                return request, error

        pending: set[asyncio.Task[Outcome]] = set()
        try:
            for request in requests:
                pending.add(asyncio.create_task(run(request)))
                if len(pending) >= concurrency:
                    done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
                    for task in done:
                        yield task.result()
            while pending:
                done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
                for task in done:
                    yield task.result()
        finally:
            # The caller stopped early or was cancelled: do not leak requests.
            for task in pending:
                task.cancel()

    async def aclose(self) -> None:
        await self._http.aclose()

    async def __aenter__(self) -> AsyncZyteClient:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.aclose()
