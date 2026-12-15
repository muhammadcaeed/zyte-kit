from __future__ import annotations

import asyncio
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from zyte_kit import AsyncZyteClient, ExtractResult

from .sink import JsonlSink


@dataclass
class ExportReport:
    succeeded: int = 0
    failed: list[tuple[str, str]] = field(default_factory=list)  # (url, reason)
    keys: list[str] = field(default_factory=list)


async def export(
    client: AsyncZyteClient,
    requests: Iterable[Mapping[str, Any]],
    sink: JsonlSink,
    *,
    concurrency: int = 10,
) -> ExportReport:
    """Fetch every request and write each successful result as one JSON line.

    Failures are counted and returned, not written: the output stays a clean
    table of pages, and the report says exactly what to retry.

    Each line is ``{"url", "fetchedAt", "result"}`` where ``result`` is the raw
    API response, so no field the API returns is lost on the way.
    """
    report = ExportReport()
    with sink:
        async for request, outcome in client.extract_many(requests, concurrency=concurrency):
            if isinstance(outcome, ExtractResult):
                record = {
                    "url": request["url"],
                    "fetchedAt": datetime.now(timezone.utc).isoformat(),
                    "result": outcome.raw,
                }
                # Writing a part is blocking I/O; keep it off the event loop.
                await asyncio.to_thread(sink.write, record)
                report.succeeded += 1
            else:
                report.failed.append((str(request.get("url")), str(outcome)))
    report.keys = list(sink.keys)
    return report
