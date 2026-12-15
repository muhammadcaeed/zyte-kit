# zyte-kit-cli

`zkit`: fetch web pages through the [Zyte API](https://docs.zyte.com/zyte-api/get-started.html)
from your terminal. One page to stdout, or thousands to JSON Lines.

```sh
npm install -g zyte-kit-cli   # Node 22+
export ZYTE_API_KEY=your-key

zkit extract https://example.com                          # Markdown
zkit extract https://shop.example/p/1 -o product          # product JSON
zkit extract https://example.com -o screenshot --save page.png
zkit batch urls.txt -o product -c 20 > products.jsonl     # one JSON line per URL
```

- **Scriptable:** data on stdout, messages on stderr; exit code 0 ok, 1 API
  error, 2 bad input.
- **Batch input** lines are URLs or full JSON requests; `#` comments allowed.
- **Safe:** no `--api-key` flag (keeps keys out of shell history), `--save`
  never overwrites without `--force`, binary never printed to a terminal.
- **Same contract** as the Python package `zyte-kit-cli`.

[Full documentation](https://github.com/muhammadcaeed/zyte-kit/blob/main/docs/cli.md) · Unofficial; not affiliated with Zyte.
