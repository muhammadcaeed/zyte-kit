# zyte-kit-export

Fetch thousands of pages through the [Zyte API](https://docs.zyte.com/zyte-api/get-started.html)
and stream them to S3 as gzipped JSON Lines, the format Snowflake, BigQuery,
Athena, Redshift and DuckDB all load natively.

```sh
pip install zyte-kit-export
```

```python
import asyncio
from zyte_kit import AsyncZyteClient
from zyte_kit_export import JsonlSink, S3Store, export


async def main(urls: list[str]) -> None:
    sink = JsonlSink(S3Store("my-bucket"), prefix="products/2026-12-15")
    async with AsyncZyteClient() as client:
        report = await export(client, ({"url": u, "product": True} for u in urls), sink)
    print(report.succeeded, report.keys, report.failed)
```

```text
s3://my-bucket/products/2026-12-15/part-00000.jsonl.gz   10 000 records each
{"url": "...", "fetchedAt": "...", "result": { full API response }}
```

- **Write-once:** S3 `If-None-Match: *` means a rerun can never overwrite data.
- **Encrypted at rest:** SSE-S3 by default, SSE-KMS with `kms_key_id`.
- **Failures reported, not written**, so the table stays clean and you know
  what to retry. `LocalStore` writes the same files to disk.

[Full documentation and loading SQL](https://github.com/muhammadcaeed/zyte-kit/blob/main/docs/export.md) · Unofficial; not affiliated with Zyte.
