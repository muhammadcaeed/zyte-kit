# CLI

`zkit` ships twice, as `zyte-kit-cli` on PyPI and on npm, with the same
commands, flags, output and exit codes. A script written against one works
with the other.

```sh
pipx install zyte-kit-cli     # or: npm install -g zyte-kit-cli
export ZYTE_API_KEY=your-key
```

## `zkit extract URL`

Fetch one page and print one thing from it.

```sh
zkit extract https://example.com                      # Markdown (default)
zkit extract https://example.com -o html              # rendered HTML
zkit extract https://shop.example/p/1 -o product      # product data as JSON
zkit extract https://example.com --json               # the full API response
zkit extract https://example.com -o screenshot --save page.png
zkit extract https://example.com --geolocation DE
zkit extract https://example.com --extra '{"javascript": false}'
```

| `-o` | Asks the API for | Prints |
| --- | --- | --- |
| `markdown` | `markdown` | text |
| `html` | `browserHtml` | text |
| `body` | `httpResponseBody` | raw bytes |
| `product` | `product` | JSON |
| `article` | `article` | JSON |
| `screenshot` | `screenshot` | PNG bytes |

Binary output is never written to a terminal; use `--save FILE` or a pipe.
`--save` never replaces an existing file unless you add `--force`.

## `zkit batch FILE`

Fetch many pages concurrently and write [JSON Lines](https://jsonlines.org) to
stdout, one line per input line, in completion order.

```sh
zkit batch urls.txt -o product -c 20 > products.jsonl
cat urls.txt | zkit batch - > pages.jsonl
```

Each input line is either a URL or a full JSON request object. Blank lines and
lines starting with `#` are skipped.

```text
# urls.txt
https://example.com/a
{"url": "https://example.com/b", "geolocation": "US", "product": true}
```

Each output line:

```json
{"url": "https://example.com/a", "ok": true, "result": {"url": "...", "markdown": "..."}}
{"url": "https://example.com/b", "ok": false, "error": {"message": "429 ...", "status": 429, "type": "/limits/over-user-limit", "title": "...", "detail": "..."}}
```

A summary (`3 succeeded, 1 failed`) goes to stderr, so stdout stays clean
JSON Lines.

## How a request is built

```mermaid
flowchart LR
    o["-o output"] --> m[merge] 
    g["--geolocation"] --> m
    e["--extra JSON"] --> m
    l[the line itself] --> m
    m --> r[request]
```

Later sources win: a field on an input line overrides `--extra`, which
overrides `--geolocation`, which overrides `-o`.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Everything succeeded |
| `1` | API or network error, missing key, or at least one batch line failed |
| `2` | Bad usage or input: unknown flag, invalid URL or JSON, file exists, file unreadable |
