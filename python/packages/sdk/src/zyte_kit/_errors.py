from __future__ import annotations

from typing import Any

# Status codes the Zyte API documents as safe to retry.
# Throttling: back off generously. Temporary: short waits, capped attempts.
THROTTLING_STATUSES = frozenset({429, 503})
TEMPORARY_STATUSES = frozenset({500, 520})


class ZyteError(Exception):
    """Base class for every error this package raises."""


class InvalidRequestError(ZyteError, ValueError):
    """The request was rejected locally, before anything was sent."""


class ZyteTransportError(ZyteError):
    """The API could not be reached: DNS, TLS, connection reset or timeout."""

    retryable = True


class ZyteApiError(ZyteError):
    """The API answered with a non-200 status.

    Attributes mirror the API's error body so callers can branch on ``type``
    (for example ``/limits/over-user-limit``) instead of parsing messages.
    """

    def __init__(self, status: int, type_: str, title: str, detail: str) -> None:
        self.status = status
        self.type = type_
        self.title = title
        self.detail = detail
        super().__init__(f"{status} {title}: {detail}" if detail else f"{status} {title}")

    @property
    def retryable(self) -> bool:
        return self.status in THROTTLING_STATUSES or self.status in TEMPORARY_STATUSES

    @property
    def throttled(self) -> bool:
        return self.status in THROTTLING_STATUSES

    @classmethod
    def from_body(cls, status: int, body: Any) -> ZyteApiError:
        """Build from a response body that may not be the JSON we expect."""
        if not isinstance(body, dict):
            body = {}
        return cls(
            status=status,
            type_=str(body.get("type", "")),
            title=str(body.get("title", "Unexpected response")),
            detail=str(body.get("detail", "")),
        )
