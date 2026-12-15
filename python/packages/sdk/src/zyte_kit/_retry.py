from __future__ import annotations

import random
from dataclasses import dataclass

from ._errors import ZyteApiError, ZyteError, ZyteTransportError


@dataclass(frozen=True)
class RetryPolicy:
    """When and how long to wait before retrying a failed request.

    Follows the Zyte API guidance: generous waits for throttling (429, 503),
    short waits for temporary failures (520, network errors), and no retry for
    errors that need a changed request (400, 401, 422, ...).

    Waits grow exponentially with full jitter, so many clients that fail
    together do not retry together. Unlike the API guidance, throttling is
    capped too: a library should never block forever by default.
    """

    max_retries: int = 5
    throttle_base_delay: float = 20.0
    error_base_delay: float = 3.0
    max_delay: float = 120.0

    def delay(self, retry: int, error: ZyteError) -> float | None:
        """Seconds to wait before retry number ``retry`` (1-based), or ``None`` to give up."""
        if retry > self.max_retries:
            return None
        if isinstance(error, ZyteApiError) and error.retryable:
            base = self.throttle_base_delay if error.throttled else self.error_base_delay
        elif isinstance(error, ZyteTransportError):
            base = self.error_base_delay
        else:
            return None
        ceiling = min(self.max_delay, base * 2 ** (retry - 1))
        return random.uniform(min(base, ceiling), ceiling)  # noqa: S311 - jitter, not crypto


DEFAULT_RETRY = RetryPolicy()
NO_RETRY = RetryPolicy(max_retries=0)
