# zyte-kit

Typed [Zyte API](https://docs.zyte.com/zyte-api/get-started.html) client for
Node.js, with no runtime dependencies: retries that follow the API's guidance,
timeouts and cancellation through `AbortSignal`, and an API key kept in a
private field that never shows up in logs.

```sh
npm install zyte-kit          # Node 22+
export ZYTE_API_KEY=your-key
```

```ts
import { ZyteClient } from "zyte-kit";

const client = new ZyteClient();
const page = await client.extract({ url: "https://example.com", markdown: true });
console.log(page.markdown);
```

Many pages, at most 20 at a time, failures as values:

```ts
const requests = urls.map((url) => ({ url, product: true }));
for await (const outcome of client.extractMany(requests, { concurrency: 20 })) {
  if (outcome.ok) console.log(outcome.request.url, outcome.result.product);
  else console.error(outcome.request.url, outcome.error.message);
}
```

- **Requests are the API's own JSON**; results add typed getters (`markdown`,
  `browserHtml`, `product`, `screenshot` as `Uint8Array` ...) over `.raw`.
- **Errors:** `InvalidRequestError`, `ZyteTransportError`, `ZyteApiError`
  (`status`, `type`, `retryable`), all `instanceof ZyteError`.
- **Same contract** as the Python package `zyte-kit`, tested against the same
  fixtures.

[Full documentation](https://github.com/muhammadcaeed/zyte-kit/blob/main/docs/sdk.md) · Unofficial; not affiliated with Zyte.
