# Shared fixtures

Recorded-shape Zyte API responses used by **both** the Python and TypeScript test
suites. Keeping them in one place means both SDKs are tested against the same
contract, so they cannot drift apart silently.

The bodies follow the shapes in the public Zyte API reference. They contain no
real data and no credentials.

| File | Scenario |
| --- | --- |
| `responses/markdown.json` | `markdown: true` request, 200 |
| `responses/browser-html.json` | `browserHtml: true` request, 200 |
| `responses/http-body.json` | `httpResponseBody: true` request, 200 (base64 body) |
| `responses/product.json` | `product: true` request, 200 |
| `responses/article.json` | `article: true` request, 200 |
| `responses/screenshot.json` | `screenshot: true` request, 200 (base64 PNG) |
| `responses/error-429.json` | Rate limited (retryable) |
| `responses/error-520.json` | Temporary download error (retryable) |
| `responses/error-400.json` | Invalid request (not retryable) |
| `responses/error-401.json` | Bad API key (not retryable) |
