from __future__ import annotations

import json
from functools import partial
from pathlib import Path

import httpx
import pytest

import zyte_kit
from conftest import FAKE_KEY, fixture_response
from zyte_kit import NO_RETRY
from zyte_kit_cli import main as cli


@pytest.fixture
def requests_seen(api_key: str, monkeypatch: pytest.MonkeyPatch) -> list[dict[str, object]]:
    """Route both CLI clients to fixtures chosen by the requested output field."""
    seen: list[dict[str, object]] = []
    by_field = {
        "markdown": "markdown",
        "product": "product",
        "browserHtml": "browser-html",
        "screenshot": "screenshot",
    }

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        seen.append(body)
        if "fail" in body["url"]:
            return fixture_response("error-400")
        name = next(name for field, name in by_field.items() if body.get(field))
        return fixture_response(name)

    transport = httpx.MockTransport(handler)
    monkeypatch.setattr(cli, "ZyteClient", partial(zyte_kit.ZyteClient, transport=transport))
    monkeypatch.setattr(
        cli,
        "AsyncZyteClient",
        partial(zyte_kit.AsyncZyteClient, transport=transport, retry=NO_RETRY),
    )
    return seen


def test_extract_prints_markdown_by_default(
    requests_seen: list[dict[str, object]], capsysbinary: pytest.CaptureFixture[bytes]
) -> None:
    assert cli.main(["extract", "https://books.toscrape.com/"]) == 0
    assert capsysbinary.readouterr().out.startswith(b"# All products")
    assert requests_seen == [{"markdown": True, "url": "https://books.toscrape.com/"}]


def test_extract_product_prints_json(
    requests_seen: list[dict[str, object]], capsysbinary: pytest.CaptureFixture[bytes]
) -> None:
    assert cli.main(["extract", "https://books.toscrape.com/", "-o", "product"]) == 0
    assert json.loads(capsysbinary.readouterr().out)["currency"] == "GBP"


def test_request_options_are_merged(requests_seen: list[dict[str, object]]) -> None:
    argv = ["extract", "https://x.com/", "--geolocation", "DE", "--extra", '{"javascript": false}']
    assert cli.main(argv) == 0
    assert requests_seen[0] == {
        "markdown": True,
        "geolocation": "DE",
        "javascript": False,
        "url": "https://x.com/",
    }


def test_save_writes_binary_and_never_overwrites_silently(
    requests_seen: list[dict[str, object]], tmp_path: Path
) -> None:
    target = tmp_path / "page.png"
    argv = ["extract", "https://x.com/", "-o", "screenshot", "--save", str(target)]
    assert cli.main(argv) == 0
    assert target.read_bytes().startswith(b"\x89PNG")
    assert cli.main(argv) == 2
    assert cli.main([*argv, "--force"]) == 0


def test_invalid_url_is_a_usage_error(
    requests_seen: list[dict[str, object]], capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["extract", "ftp://x.com"]) == 2
    assert "invalid input" in capsys.readouterr().err
    assert requests_seen == []


def test_api_error_exits_1_without_leaking_key(
    requests_seen: list[dict[str, object]], capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["extract", "https://x.com/fail"]) == 1
    err = capsys.readouterr().err
    assert "400 Invalid request" in err
    assert FAKE_KEY not in err


def test_batch_writes_one_json_line_per_input(
    requests_seen: list[dict[str, object]],
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = tmp_path / "urls.txt"
    source.write_text(
        "# comments and blank lines are skipped\n\n"
        "https://books.toscrape.com/\n"
        '{"url": "https://books.toscrape.com/p", "product": true, "markdown": false}\n'
        "https://x.com/fail\n"
    )
    assert cli.main(["batch", str(source), "-c", "2"]) == 1

    out, err = capsys.readouterr()
    records = {r["url"]: r for r in map(json.loads, out.splitlines())}
    assert records["https://books.toscrape.com/"]["result"]["markdown"].startswith("# All")
    assert records["https://books.toscrape.com/p"]["result"]["product"]["name"]
    assert records["https://x.com/fail"]["error"]["type"] == "/request/invalid"
    assert "2 succeeded, 1 failed" in err


def test_batch_rejects_malformed_json_line(
    requests_seen: list[dict[str, object]], tmp_path: Path
) -> None:
    source = tmp_path / "bad.jsonl"
    source.write_text('{"url": \n')
    assert cli.main(["batch", str(source)]) == 2


def test_missing_key_is_reported(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("ZYTE_API_KEY", raising=False)
    assert cli.main(["extract", "https://x.com/"]) == 1
    assert "ZYTE_API_KEY" in capsys.readouterr().err
