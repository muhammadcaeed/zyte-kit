from __future__ import annotations

import gzip
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import boto3
import httpx
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from conftest import fixture_response
from zyte_kit import NO_RETRY, AsyncZyteClient
from zyte_kit_export import JsonlSink, LocalStore, S3Store, export


def read_part(data: bytes) -> list[dict[str, Any]]:
    return [json.loads(line) for line in gzip.decompress(data).decode().splitlines()]


@pytest.fixture
def s3() -> Iterator[Any]:
    with mock_aws():
        client = boto3.client("s3", region_name="us-east-1")
        client.create_bucket(Bucket="pages")
        yield client


async def test_export_to_s3_writes_parts_and_reports_failures(api_key: str, s3: Any) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return fixture_response("error-400" if b"/fail" in request.content else "product")

    urls = [f"https://books.toscrape.com/{i}" for i in range(5)] + ["https://x.com/fail"]
    sink = JsonlSink(S3Store("pages", client=s3), "products/dt=2026-12-15", records_per_part=2)
    async with AsyncZyteClient(transport=httpx.MockTransport(handler), retry=NO_RETRY) as client:
        report = await export(client, ({"url": u, "product": True} for u in urls), sink)

    assert report.succeeded == 5
    assert report.failed == [("https://x.com/fail", "400 Invalid request: " + _detail("error-400"))]
    assert report.keys == [f"products/dt=2026-12-15/part-{i:05d}.jsonl.gz" for i in range(3)]

    obj = s3.get_object(Bucket="pages", Key=report.keys[0])
    assert obj["ServerSideEncryption"] == "AES256"
    rows = read_part(obj["Body"].read())
    assert len(rows) == 2
    assert rows[0]["result"]["product"]["currency"] == "GBP"
    assert {"url", "fetchedAt", "result"} <= rows[0].keys()


def test_s3_store_never_overwrites(s3: Any) -> None:
    store = S3Store("pages", client=s3)
    store.put("a/part-00000.jsonl.gz", b"first")
    with pytest.raises(ClientError, match="PreconditionFailed"):
        store.put("a/part-00000.jsonl.gz", b"second")


def test_local_store_uses_same_layout_and_never_overwrites(tmp_path: Path) -> None:
    with JsonlSink(LocalStore(tmp_path), "run-1") as sink:
        sink.write({"url": "https://a.com"})
    assert read_part((tmp_path / "run-1/part-00000.jsonl.gz").read_bytes()) == [
        {"url": "https://a.com"}
    ]
    with pytest.raises(FileExistsError), JsonlSink(LocalStore(tmp_path), "run-1") as sink:
        sink.write({"url": "https://a.com"})


def test_empty_export_writes_nothing(tmp_path: Path) -> None:
    with JsonlSink(LocalStore(tmp_path), "empty") as sink:
        pass
    assert sink.keys == []
    assert not (tmp_path / "empty").exists()


@pytest.mark.parametrize("prefix", ["", "/", "../escape", "a/../../b"])
def test_rejects_prefixes_that_escape(tmp_path: Path, prefix: str) -> None:
    with pytest.raises(ValueError, match="invalid prefix"):
        JsonlSink(LocalStore(tmp_path), prefix)


def _detail(name: str) -> str:
    return str(json.loads(fixture_response(name).content)["detail"])
