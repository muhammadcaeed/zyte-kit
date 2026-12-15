# SDK

`zyte-kit` on PyPI (one dependency: `httpx`) and on npm (no dependencies).
Both expose the same contract.

## Create a client

=== "Python"

    ```python
    from zyte_kit import AsyncZyteClient, NO_RETRY, RetryPolicy, ZyteClient

    client = ZyteClient()                               # key from ZYTE_API_KEY
    client = ZyteClient("key", timeout=60)              # explicit key, 60 s timeout
    client = ZyteClient(retry=RetryPolicy(max_retries=2))
    client = ZyteClient(retry=NO_RETRY)                 # fail fast
    aclient = AsyncZyteClient()                         # same options, async
    ```

=== "TypeScript"

    ```ts
    import { NO_RETRY, DEFAULT_RETRY, ZyteClient } from "zyte-kit";

    new ZyteClient();                                   // key from ZYTE_API_KEY
    new ZyteClient({ apiKey: "key", timeoutMs: 60_000 });
    new ZyteClient({ retry: { ...DEFAULT_RETRY, maxRetries: 2 } });
    new ZyteClient({ retry: NO_RETRY });
    ```

| Option | Default | Notes |
| --- | --- | --- |
| API key | `ZYTE_API_KEY` | Missing key fails at construction, not on the first request |
| endpoint | `https://api.zyte.com/v1/extract` | Must be `https`; `http` allowed for `localhost` only |
| timeout | 180 s per attempt | Browser rendering can be slow |
| retry | 5 retries, 120 s longest wait | See [ADR 0003](adr/0003-retry-policy.md) |

## Requests

A request is the [Zyte API request body](https://docs.zyte.com/zyte-api/usage/reference.html),
camelCase, passed through unchanged. Only the URL is checked locally.

```python
client.extract({
    "url": "https://example.com/product/1",
    "product": True,
    "geolocation": "DE",
})
```

Why not typed request objects? See [ADR 0002](adr/0002-pass-the-request-through.md).

## Results

`ExtractResult` keeps the full response in `raw` and adds typed accessors for
the fields people use most. Base64 fields are decoded for you.

| Python | TypeScript | Type |
| --- | --- | --- |
| `url` | `url` | `str` |
| `status_code` | `statusCode` | `int \| None` |
| `markdown` | `markdown` | `str \| None` |
| `browser_html` | `browserHtml` | `str \| None` |
| `http_response_body` | `httpResponseBody` | `bytes` / `Uint8Array \| None` |
| `screenshot` | `screenshot` | `bytes` / `Uint8Array \| None` |
| `product` | `product` | `dict` / `object \| None` |
| `article` | `article` | `dict` / `object \| None` |
| `raw` | `raw` | the whole response |

## Batches

`extract_many` (async Python) and `extractMany` yield one outcome per request,
in completion order, with at most `concurrency` in flight. See
[Architecture](architecture.md#many-requests).

| | Python | TypeScript |
| --- | --- | --- |
| Outcome | `(request, ExtractResult \| ZyteError)` | `{ request, ok: true, result } \| { request, ok: false, error }` |
| Input | any iterable | iterable or async iterable |
| Cancel | `break` / close the generator | `break`, or abort an `AbortSignal` |

## Errors

| Error | When | Retried |
| --- | --- | --- |
| `InvalidRequestError` | Bad URL, bad endpoint; nothing was sent | No |
| `ZyteTransportError` | DNS, TLS, connection reset, timeout | Yes, short waits |
| `ZyteApiError` 429, 503 | Throttled | Yes, long waits |
| `ZyteApiError` 500, 520 | Temporary API or website failure | Yes, short waits |
| `ZyteApiError` other | Bad request, bad key, banned site... | No |

In Python, `InvalidRequestError` is also a `ValueError`, so existing
`except ValueError` handlers keep working.
