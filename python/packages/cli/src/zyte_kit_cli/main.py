"""``zkit``: fetch one page or a batch of pages through the Zyte API.

Output contract (shared with the npm CLI, see docs/cli.md):

* ``zkit extract URL`` prints the requested field to stdout.
* ``zkit batch FILE`` prints one JSON object per input line (JSON Lines).
* Diagnostics go to stderr. Exit codes: 0 ok, 1 API or network error,
  2 bad usage or invalid input.
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import json
import sys
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path
from typing import Any, TextIO

from zyte_kit import AsyncZyteClient, ExtractResult, InvalidRequestError, ZyteClient, ZyteError

EXIT_OK, EXIT_API_ERROR, EXIT_USAGE = 0, 1, 2

# What each output option asks the API for, and how to print the answer.
# Adding an output is one line here; nothing else changes.
OUTPUTS: dict[str, tuple[dict[str, Any], Callable[[ExtractResult], Any]]] = {
    "markdown": ({"markdown": True}, lambda r: r.markdown),
    "html": ({"browserHtml": True}, lambda r: r.browser_html),
    "body": ({"httpResponseBody": True}, lambda r: r.http_response_body),
    "product": ({"product": True}, lambda r: r.product),
    "article": ({"article": True}, lambda r: r.article),
    "screenshot": ({"screenshot": True}, lambda r: r.screenshot),
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="zkit",
        description="Fetch web pages through the Zyte API. Reads the key from ZYTE_API_KEY.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "-o",
        "--output",
        choices=sorted(OUTPUTS),
        default="markdown",
        help="what to fetch (default: markdown)",
    )
    common.add_argument("--geolocation", metavar="CC", help="country code, for example US or DE")
    common.add_argument(
        "--extra",
        metavar="JSON",
        type=_json_object,
        default={},
        help="more Zyte API request fields as a JSON object, e.g. '{\"javascript\": false}'",
    )

    extract = commands.add_parser("extract", parents=[common], help="fetch one URL")
    extract.add_argument("url")
    extract.add_argument("--json", action="store_true", help="print the full API response")
    extract.add_argument(
        "--save", type=Path, metavar="FILE", help="write the output to FILE instead of stdout"
    )
    extract.add_argument("--force", action="store_true", help="allow --save to overwrite")

    batch = commands.add_parser(
        "batch", parents=[common], help="fetch many URLs, write JSON Lines to stdout"
    )
    batch.add_argument(
        "input", help="file with one URL or JSON request object per line, or - for stdin"
    )
    batch.add_argument("-c", "--concurrency", type=_positive_int, default=10)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "extract":
            return _extract(args)
        return asyncio.run(_batch(args))
    except InvalidRequestError as error:
        _fail(f"invalid input: {error}")
        return EXIT_USAGE
    except ZyteError as error:
        _fail(str(error))
        return EXIT_API_ERROR
    except FileExistsError as error:
        _fail(f"{error.filename} exists; pass --force to overwrite")
        return EXIT_USAGE
    except OSError as error:
        _fail(f"{error.filename}: {error.strerror}")
        return EXIT_USAGE


def _extract(args: argparse.Namespace) -> int:
    request = _request(args, {"url": args.url})
    with ZyteClient() as client:
        result = client.extract(request)

    value = result.raw if args.json else OUTPUTS[args.output][1](result)
    data = value if isinstance(value, bytes) else _as_text(value).encode()
    if args.save:
        with args.save.open("wb" if args.force else "xb") as file:
            file.write(data)
    elif isinstance(value, bytes) and sys.stdout.isatty():
        _fail(f"refusing to print binary {args.output} to a terminal; use --save FILE")
        return EXIT_USAGE
    else:
        sys.stdout.buffer.write(data)
        sys.stdout.flush()
    return EXIT_OK


async def _batch(args: argparse.Namespace) -> int:
    with _open_input(args.input) as source:
        return await _run_batch(args, source)


async def _run_batch(args: argparse.Namespace, source: TextIO) -> int:
    requests = (_request(args, line) for line in _read_lines(source))
    succeeded = failed = 0
    async with AsyncZyteClient() as client:
        async for request, outcome in client.extract_many(requests, concurrency=args.concurrency):
            if isinstance(outcome, ExtractResult):
                succeeded += 1
                record = {"url": request["url"], "ok": True, "result": outcome.raw}
            else:
                failed += 1
                record = {"url": request.get("url"), "ok": False, "error": _error_dict(outcome)}
            _write_line(sys.stdout, record)
    _fail(f"{succeeded} succeeded, {failed} failed")
    return EXIT_OK if failed == 0 else EXIT_API_ERROR


def _request(args: argparse.Namespace, base: dict[str, Any]) -> dict[str, Any]:
    """Merge, lowest priority first: output option, --geolocation, --extra, the line itself."""
    request: dict[str, Any] = dict(OUTPUTS[args.output][0])
    if args.geolocation:
        request["geolocation"] = args.geolocation
    request.update(args.extra)
    request.update(base)
    return request


def _open_input(name: str) -> contextlib.AbstractContextManager[TextIO]:
    if name == "-":
        return contextlib.nullcontext(sys.stdin)
    return Path(name).open(encoding="utf-8")


def _read_lines(file: TextIO) -> Iterator[dict[str, Any]]:
    for number, raw in enumerate(file, start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if not line.startswith("{"):
            yield {"url": line}
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as error:
            raise InvalidRequestError(f"line {number}: {error.msg}") from error
        if not isinstance(value, dict):
            raise InvalidRequestError(f"line {number}: expected a JSON object")
        yield value


def _error_dict(error: ZyteError) -> dict[str, Any]:
    fields = ("status", "type", "title", "detail")
    return {"message": str(error)} | {f: getattr(error, f) for f in fields if hasattr(error, f)}


def _as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value if value.endswith("\n") else value + "\n"
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def _write_line(stream: TextIO, record: dict[str, Any]) -> None:
    stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    stream.flush()


def _fail(message: str) -> None:
    print(f"zkit: {message}", file=sys.stderr)


def _json_object(text: str) -> dict[str, Any]:
    try:
        value = json.loads(text)
    except json.JSONDecodeError as error:
        raise argparse.ArgumentTypeError(f"not valid JSON: {error.msg}") from error
    if not isinstance(value, dict):
        raise argparse.ArgumentTypeError("must be a JSON object")
    return value


def _positive_int(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return value
