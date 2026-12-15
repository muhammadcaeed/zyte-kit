# 0007. Export gzipped JSON Lines to object storage, write-once

**Status:** accepted

## Context

Scraped data usually ends up in a warehouse: Snowflake, BigQuery, Athena,
Redshift, Databricks. Writing a client for each means four sets of
credentials, schemas and failure modes to maintain.

## Decision

- One format, gzipped JSON Lines, in fixed-size parts
  (`part-00000.jsonl.gz`, 10 000 records each), on object storage. Every major
  warehouse loads it natively; the docs show the `COPY` / `LOAD` statement for
  each.
- Each record keeps the raw API response under `result`, plus `url` and
  `fetchedAt`. Schema decisions happen in the warehouse, where they are
  cheap to change, not in the exporter.
- Write-once: S3 `If-None-Match: *`, local files in exclusive-create mode. A
  rerun with the same prefix fails rather than replacing data.
- Encrypted at rest by default. Failures are reported, not written.
- The `Store` protocol has one method (`put(key, data)`), so adding GCS or
  Azure Blob is a small class, not a redesign.

## Consequences

- No warehouse-specific code or credentials in the toolkit.
- Loading is one extra step in the warehouse. That step is a single statement
  and is usually scheduled there anyway.
- Parts are written in completion order, not input order. Each record carries
  its URL, so order does not matter for loading.
