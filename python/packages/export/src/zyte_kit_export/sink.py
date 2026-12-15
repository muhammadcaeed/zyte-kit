"""Where exported records go.

One format, gzipped JSON Lines in numbered parts, is what Snowflake, BigQuery,
Athena, Spark and DuckDB all load natively. So the sink only needs to know how
to *store bytes under a key*; a new destination is one small ``Store``.
"""

from __future__ import annotations

import gzip
import io
import json
from collections.abc import Mapping
from pathlib import Path, PurePosixPath
from types import TracebackType
from typing import TYPE_CHECKING, Any, Protocol

if TYPE_CHECKING:
    from mypy_boto3_s3 import S3Client


class Store(Protocol):
    def put(self, key: str, data: bytes) -> None:
        """Store ``data`` under ``key``. Must refuse to overwrite an existing key."""


class S3Store:
    """Write objects to S3, encrypted at rest, never overwriting.

    ``If-None-Match: *`` makes S3 reject a write to a key that already exists,
    so re-running an export with the same prefix fails loudly instead of
    silently replacing yesterday's data.
    """

    def __init__(
        self, bucket: str, *, client: S3Client | None = None, kms_key_id: str | None = None
    ) -> None:
        if client is None:
            import boto3  # noqa: PLC0415 - keep import cost off the LocalStore path

            client = boto3.client("s3")
        self._client = client
        self._bucket = bucket
        self._encryption: dict[str, Any] = (
            {"ServerSideEncryption": "aws:kms", "SSEKMSKeyId": kms_key_id}
            if kms_key_id
            else {"ServerSideEncryption": "AES256"}
        )

    def put(self, key: str, data: bytes) -> None:
        self._client.put_object(
            Bucket=self._bucket,
            Key=key,
            Body=data,
            ContentType="application/gzip",
            IfNoneMatch="*",
            **self._encryption,
        )


class LocalStore:
    """Write files under a directory. Same layout as S3, handy for development."""

    def __init__(self, root: Path) -> None:
        self._root = root

    def put(self, key: str, data: bytes) -> None:
        path = self._root / key
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as file:  # "x": fail if it exists
            file.write(data)


class JsonlSink:
    """Buffer records and write them as ``{prefix}/part-00000.jsonl.gz``, ...

    A part is written when it reaches ``records_per_part`` and on ``close()``,
    so memory stays bounded however many pages are exported.
    """

    def __init__(self, store: Store, prefix: str, *, records_per_part: int = 10_000) -> None:
        self._store = store
        self._prefix = _safe_prefix(prefix)
        self._records_per_part = records_per_part
        self._buffer: list[str] = []
        self.keys: list[str] = []

    def write(self, record: Mapping[str, Any]) -> None:
        self._buffer.append(json.dumps(record, ensure_ascii=False, separators=(",", ":")))
        if len(self._buffer) >= self._records_per_part:
            self._flush()

    def close(self) -> None:
        if self._buffer:
            self._flush()

    def _flush(self) -> None:
        key = f"{self._prefix}/part-{len(self.keys):05d}.jsonl.gz"
        data = io.BytesIO()
        with gzip.GzipFile(fileobj=data, mode="wb", mtime=0) as gz:
            gz.write(("\n".join(self._buffer) + "\n").encode())
        self._store.put(key, data.getvalue())
        self.keys.append(key)
        self._buffer.clear()

    def __enter__(self) -> JsonlSink:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()


def _safe_prefix(prefix: str) -> str:
    """Keys must stay inside the prefix: no absolute paths, no '..'."""
    path = PurePosixPath(prefix.strip("/"))
    if not prefix.strip("/") or ".." in path.parts:
        raise ValueError(f"invalid prefix: {prefix!r}")
    return str(path)
