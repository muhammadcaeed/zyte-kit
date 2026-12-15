from __future__ import annotations

import pytest

from zyte_kit import RetryPolicy, ZyteApiError, ZyteTransportError

throttled = ZyteApiError(429, "/limits/over-user-limit", "Throttled", "")
temporary = ZyteApiError(520, "/download/temporary-error", "Temporary", "")
invalid = ZyteApiError(400, "/request/invalid", "Invalid", "")


@pytest.mark.parametrize("retry", [1, 2, 3, 4, 5])
def test_throttling_waits_grow_and_stay_bounded(retry: int) -> None:
    policy = RetryPolicy()
    delay = policy.delay(retry, throttled)
    assert delay is not None
    assert policy.throttle_base_delay <= delay <= min(policy.max_delay, 20 * 2 ** (retry - 1))


def test_temporary_errors_wait_less_than_throttling() -> None:
    policy = RetryPolicy()
    delay = policy.delay(1, temporary)
    assert delay is not None
    assert delay < policy.throttle_base_delay


def test_network_errors_are_retried() -> None:
    assert RetryPolicy().delay(1, ZyteTransportError("reset")) is not None


def test_client_errors_are_never_retried() -> None:
    assert RetryPolicy().delay(1, invalid) is None


def test_stops_after_max_retries() -> None:
    policy = RetryPolicy(max_retries=2)
    assert policy.delay(2, temporary) is not None
    assert policy.delay(3, temporary) is None
