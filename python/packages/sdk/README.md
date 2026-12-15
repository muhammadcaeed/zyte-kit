# zyte-kit

Typed Python client for the [Zyte API](https://docs.zyte.com/zyte-api/get-started.html):
sync and async, retries that follow the API's guidance, timeouts on by
default, and an API key that never shows up in logs or errors.

```sh
pip install zyte-kit
export ZYTE_API_KEY=your-key
```

```python
from zyte_kit import ZyteClient

with ZyteClient() as client:
    page = client.extract({"url": "https://example.com", "markdown": True})
    print(page.markdown)
```

Hundreds of pages, at most 20 at a time, failures returned instead of raised:

```python
import asyncio
from zyte_kit import AsyncZyteClient, ExtractResult


async def main(urls: list[str]) -> None:
    async with AsyncZyteClient() as client:
        requests = ({"url": u, "product": True} for u in urls)
        async for request, outcome in client.extract_many(requests, concurrency=20):
            if isinstance(outcome, ExtractResult):
                print(request["url"], outcome.product)
            else:
                print(request["url"], "failed:", outcome)
```

- **Requests are the API's own JSON**, so every API feature works without
  waiting for a release here.
- **Results** keep the full response in `.raw` and add typed accessors:
  `markdown`, `browser_html`, `product`, `article`, `screenshot` (bytes) ...
- **Errors** are `ZyteError` subclasses: `InvalidRequestError` (nothing sent),
  `ZyteTransportError`, `ZyteApiError` (with `status`, `type`, `retryable`).
- **Retries:** throttling waits long, temporary errors wait short, other
  errors fail at once; capped at 5 retries. Tune with `RetryPolicy`.

[Full documentation](https://github.com/muhammadcaeed/zyte-kit/blob/main/docs/sdk.md) · Unofficial; not affiliated with Zyte.
