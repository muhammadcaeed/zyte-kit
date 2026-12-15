import { describe, expect, it } from "vitest";

import { DEFAULT_RETRY, retryDelay, ZyteApiError, ZyteTransportError } from "../src/index.js";

const throttled = new ZyteApiError(429, "/limits/over-user-limit", "Throttled", "");
const temporary = new ZyteApiError(520, "/download/temporary-error", "Temporary", "");
const invalid = new ZyteApiError(400, "/request/invalid", "Invalid", "");

describe("retryDelay", () => {
  it.each([1, 2, 3, 4, 5])("keeps throttling waits within bounds on retry %i", (retry) => {
    for (const random of [0, 0.5, 0.999]) {
      const delay = retryDelay(DEFAULT_RETRY, retry, throttled, () => random);
      expect(delay).toBeGreaterThanOrEqual(DEFAULT_RETRY.throttleBaseDelayMs);
      expect(delay).toBeLessThanOrEqual(
        Math.min(DEFAULT_RETRY.maxDelayMs, 20_000 * 2 ** (retry - 1)),
      );
    }
  });

  it("waits less for temporary errors than for throttling", () => {
    const delay = retryDelay(DEFAULT_RETRY, 1, temporary, () => 0.999) ?? Infinity;
    expect(delay).toBeLessThan(DEFAULT_RETRY.throttleBaseDelayMs);
  });

  it("retries network errors but never client errors", () => {
    expect(retryDelay(DEFAULT_RETRY, 1, new ZyteTransportError("reset"))).toBeDefined();
    expect(retryDelay(DEFAULT_RETRY, 1, invalid)).toBeUndefined();
  });

  it("stops after maxRetries", () => {
    const policy = { ...DEFAULT_RETRY, maxRetries: 2 };
    expect(retryDelay(policy, 2, temporary)).toBeDefined();
    expect(retryDelay(policy, 3, temporary)).toBeUndefined();
  });
});
