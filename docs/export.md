# Data export

`zyte-kit-export` fetches pages concurrently and streams the results to object
storage as gzipped [JSON Lines](https://jsonlines.org). Every major warehouse
loads that format natively, so one exporter covers Snowflake, BigQuery,
Athena, Redshift, Databricks and DuckDB.

```mermaid
flowchart LR
    req[Requests] --> exp[export]
    exp -->|concurrent, retried| api[(Zyte API)]
    exp --> sink[JsonlSink<br/>10 000 records per part]
    sink --> s3[("s3://bucket/prefix/<br/>part-00000.jsonl.gz<br/>part-00001.jsonl.gz")]
    s3 --> sf[Snowflake]
    s3 --> bq[BigQuery]
    s3 --> at[Athena]
```

## Use it

```python
import asyncio
from zyte_kit import AsyncZyteClient
from zyte_kit_export import JsonlSink, S3Store, export

async def main() -> None:
    urls = open("urls.txt").read().split()
    sink = JsonlSink(S3Store("my-bucket"), prefix="products/2026-12-15")
    async with AsyncZyteClient() as client:
        report = await export(client, ({"url": u, "product": True} for u in urls), sink)
    print(report.succeeded, "written to", report.keys)
    for url, reason in report.failed:
        print("retry later:", url, reason)

asyncio.run(main())
```

`LocalStore(Path("out"))` writes the same files to disk, for testing or for
loaders that read local files.

## What lands in storage

One line per successful page:

```json
{"url": "https://shop.example/p/1", "fetchedAt": "2026-12-15T10:00:00+00:00", "result": {"url": "...", "statusCode": 200, "product": {"name": "...", "price": "51.77"}}}
```

`result` is the raw API response, so nothing the API returned is lost. Failed
pages are not written; they are listed in `report.failed` with the reason, so
the table stays clean and you know exactly what to retry.

## Safe by default

- **Write-once.** S3 writes use `If-None-Match: *`. Running the same export
  twice with the same prefix fails instead of silently replacing data. Use a
  new prefix per run (a date or run id).
- **Encrypted at rest.** SSE-S3 by default; pass `kms_key_id` for SSE-KMS.
- **Safe keys.** Prefixes are validated; `..` and empty prefixes are rejected.
- **Credentials** come from the standard AWS chain (role, profile, env), never
  from code.

## Load it

=== "Snowflake"

    ```sql
    CREATE STAGE pages URL = 's3://my-bucket/products/' STORAGE_INTEGRATION = my_s3;
    CREATE TABLE products (url STRING, fetched_at TIMESTAMP_TZ, result VARIANT);

    COPY INTO products
    FROM (SELECT $1:url, $1:fetchedAt, $1:result FROM @pages)
    FILE_FORMAT = (TYPE = JSON COMPRESSION = GZIP);

    SELECT result:product:name::STRING, result:product:price::NUMBER(10,2) FROM products;
    ```

=== "BigQuery"

    BigQuery loads from Cloud Storage. Copy the parts across with the
    [Storage Transfer Service](https://cloud.google.com/storage-transfer-service)
    or `gcloud storage cp`, then:

    ```sh
    bq load --source_format=NEWLINE_DELIMITED_JSON --autodetect \
      mydataset.products 'gs://my-bucket/products/2026-12-15/*.jsonl.gz'
    ```

    Or query in place from S3 with [BigQuery Omni](https://cloud.google.com/bigquery/docs/omni-introduction).

=== "Athena"

    ```sql
    CREATE EXTERNAL TABLE products (
      url string,
      fetchedAt string,
      result struct<statusCode:int, product:struct<name:string, price:string>>
    )
    ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
    LOCATION 's3://my-bucket/products/2026-12-15/';
    ```

=== "DuckDB"

    ```sql
    SELECT result.product.name, result.product.price
    FROM read_json('s3://my-bucket/products/2026-12-15/*.jsonl.gz');
    ```

Why one format instead of a client per warehouse: [ADR 0007](adr/0007-export-format.md).
