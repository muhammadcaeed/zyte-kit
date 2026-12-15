from __future__ import annotations

import asyncio

import httpx
import pytest

from conftest import fixture_response
from zyte_kit import AsyncZyteClient, ExtractResult, ZyteApiError, ZyteError


async def test_extract(api_key: str) -> None:
    client = AsyncZyteClient(transport=httpx.MockTransport(lambda _: fixture_response("article")))
    async with client:
        result = await client.extract({"url": "https://example.com/blog/x", "article": True})
    assert result.article is not None
    assert result.article["headline"].startswith("Scaling crawlers")


async def test_extract_many_bounds_concurrency_and_yields_errors(api_key: str) -> None:
    in_flight = peak = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal in_flight, peak
        in_flight += 1
        peak = max(peak, in_flight)
        await asyncio.sleep(0.01)
        in_flight -= 1
        failing = request.content and b"/fail" in request.content
        return fixture_response("error-400" if failing else "markdown")

    urls = [f"https://example.com/{i}" for i in range(20)] + ["https://example.com/fail"]
    async with AsyncZyteClient(transport=httpx.MockTransport(handler)) as client:
        outcomes = [o async for o in client.extract_many(({"url": u} for u in urls), concurrency=4)]

    assert peak == 4
    assert len(outcomes) == len(urls)
    errors = [(req, out) for req, out in outcomes if isinstance(out, ZyteError)]
    assert [req["url"] for req, _ in errors] == ["https://example.com/fail"]
    assert isinstance(errors[0][1], ZyteApiError)
    assert sum(isinstance(out, ExtractResult) for _, out in outcomes) == 20


async def test_extract_many_reports_invalid_urls_per_item(api_key: str) -> None:
    async with AsyncZyteClient(
        transport=httpx.MockTransport(lambda _: fixture_response("markdown"))
    ) as c:
        outcomes = [o async for o in c.extract_many([{"url": "nope"}, {"url": "https://ok.com"}])]
    assert sum(isinstance(out, ZyteError) for _, out in outcomes) == 1


async def test_extract_many_cancels_pending_work_when_caller_stops(api_key: str) -> None:
    started = 0

    async def handler(_: httpx.Request) -> httpx.Response:
        nonlocal started
        started += 1
        await asyncio.sleep(0.05)
        return fixture_response("markdown")

    async with AsyncZyteClient(transport=httpx.MockTransport(handler)) as client:
        batch = client.extract_many(
            ({"url": f"https://e.com/{i}"} for i in range(100)), concurrency=5
        )
        async for _ in batch:
            break
        await batch.aclose()

    assert started < 10


async def test_rejects_zero_concurrency(api_key: str) -> None:
    async with AsyncZyteClient() as client:
        with pytest.raises(ValueError, match="concurrency"):
            [o async for o in client.extract_many([], concurrency=0)]
