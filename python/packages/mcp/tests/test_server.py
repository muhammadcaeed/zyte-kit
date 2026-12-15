from __future__ import annotations

import base64
import json
from typing import Any

import httpx
import pytest
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, ImageContent, TextContent

from conftest import FAKE_KEY, fixture_response
from zyte_kit import NO_RETRY, AsyncZyteClient
from zyte_kit_mcp import create_server
from zyte_kit_mcp.server import truncate


def server_answering(name: str, seen: list[dict[str, Any]] | None = None) -> MCPServer[None]:
    def handler(request: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(json.loads(request.content))
        return fixture_response(name)

    client = AsyncZyteClient(transport=httpx.MockTransport(handler), retry=NO_RETRY)
    return create_server(client)


async def call(server: MCPServer[None], name: str, arguments: dict[str, Any]) -> CallToolResult:
    result = await server.call_tool(name, arguments)
    assert isinstance(result, CallToolResult)
    return result


async def test_every_tool_is_declared_read_only(api_key: str) -> None:
    tools = await server_answering("markdown").list_tools()
    assert {t.name for t in tools} == {
        "fetch_page",
        "extract_product",
        "extract_article",
        "screenshot",
    }
    for tool in tools:
        assert tool.annotations is not None
        assert tool.annotations.read_only_hint is True


async def test_fetch_page_returns_markdown(api_key: str) -> None:
    seen: list[dict[str, Any]] = []
    result = await call(
        server_answering("markdown", seen),
        "fetch_page",
        {"url": "https://books.toscrape.com/", "geolocation": "GB"},
    )
    assert isinstance(result.content[0], TextContent)
    assert result.content[0].text.startswith("# All products")
    assert seen == [{"url": "https://books.toscrape.com/", "markdown": True, "geolocation": "GB"}]


async def test_fetch_page_html_asks_for_browser_html(api_key: str) -> None:
    seen: list[dict[str, Any]] = []
    await call(
        server_answering("browser-html", seen),
        "fetch_page",
        {"url": "https://books.toscrape.com/", "format": "html"},
    )
    assert seen[0]["browserHtml"] is True


async def test_fetch_page_rejects_oversized_max_chars(api_key: str) -> None:
    with pytest.raises(ToolError):
        await call(
            server_answering("markdown"),
            "fetch_page",
            {"url": "https://books.toscrape.com/", "max_chars": 10**9},
        )


async def test_extract_product_returns_structured_data(api_key: str) -> None:
    result = await call(
        server_answering("product"), "extract_product", {"url": "https://books.toscrape.com/x"}
    )
    assert result.structured_content is not None
    assert result.structured_content["price"] == "51.77"


async def test_screenshot_returns_png_image(api_key: str) -> None:
    result = await call(
        server_answering("screenshot"), "screenshot", {"url": "https://books.toscrape.com/"}
    )
    image = result.content[0]
    assert isinstance(image, ImageContent)
    assert image.mime_type == "image/png"
    assert base64.b64decode(image.data).startswith(b"\x89PNG")


async def test_api_errors_reach_the_agent_without_the_key(api_key: str) -> None:
    with pytest.raises(ToolError, match="429") as caught:
        await call(
            server_answering("error-429"), "fetch_page", {"url": "https://books.toscrape.com/"}
        )
    assert FAKE_KEY not in str(caught.value)


async def test_invalid_url_is_reported_as_tool_error(api_key: str) -> None:
    with pytest.raises(ToolError, match="http"):
        await call(server_answering("markdown"), "fetch_page", {"url": "file:///etc/passwd"})


def test_truncate_marks_what_was_cut() -> None:
    assert truncate("abc", 5) == "abc"
    assert truncate("abcdef", 2) == "ab\n\n[truncated 4 characters]"
