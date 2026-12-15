from __future__ import annotations

import base64
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ExtractResult:
    """A successful API response.

    ``raw`` is the response exactly as the API returned it. The properties give
    typed access to the common fields and decode base64 where the API encodes.
    A property is ``None`` when its field was not requested.
    """

    raw: Mapping[str, Any]

    @property
    def url(self) -> str:
        return str(self.raw["url"])

    @property
    def status_code(self) -> int | None:
        """The target website's status code (not the API's)."""
        value = self.raw.get("statusCode")
        return int(value) if value is not None else None

    @property
    def markdown(self) -> str | None:
        return self.raw.get("markdown")

    @property
    def browser_html(self) -> str | None:
        return self.raw.get("browserHtml")

    @property
    def http_response_body(self) -> bytes | None:
        return _b64decode(self.raw.get("httpResponseBody"))

    @property
    def screenshot(self) -> bytes | None:
        return _b64decode(self.raw.get("screenshot"))

    @property
    def product(self) -> Mapping[str, Any] | None:
        return self.raw.get("product")

    @property
    def article(self) -> Mapping[str, Any] | None:
        return self.raw.get("article")


def _b64decode(value: str | None) -> bytes | None:
    return base64.b64decode(value, validate=True) if value is not None else None
