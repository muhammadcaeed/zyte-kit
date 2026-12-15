from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from urllib.parse import urlsplit

from ._errors import InvalidRequestError

MAX_URL_LENGTH = 8192  # documented API limit
LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


def validate_url(url: object) -> str:
    """Reject URLs the API would refuse, or that could leak credentials.

    Failing here gives a clear message without spending an API call.
    """
    if not isinstance(url, str) or not url:
        raise InvalidRequestError("'url' must be a non-empty string")
    if len(url) > MAX_URL_LENGTH:
        raise InvalidRequestError(f"'url' is longer than {MAX_URL_LENGTH} characters")
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https"):
        raise InvalidRequestError("'url' must start with http:// or https://")
    if not parts.hostname:
        raise InvalidRequestError("'url' has no host")
    if parts.username or parts.password:
        # Credentials in a URL end up in logs and third-party systems.
        raise InvalidRequestError("'url' must not contain a username or password")
    return url


def validate_request(request: Mapping[str, Any]) -> dict[str, Any]:
    """Return a copy of ``request`` that is safe to send."""
    body = dict(request)
    validate_url(body.get("url"))
    return body


def validate_endpoint(endpoint: str) -> str:
    """The API key travels in every request, so only allow TLS (or a local test server)."""
    parts = urlsplit(endpoint)
    if parts.scheme == "https" or (parts.scheme == "http" and parts.hostname in LOCAL_HOSTS):
        return endpoint
    raise InvalidRequestError("endpoint must use https:// (plain http is allowed for localhost)")
