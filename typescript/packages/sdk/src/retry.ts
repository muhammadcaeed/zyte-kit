import { ZyteApiError, ZyteTransportError, type ZyteError } from "./errors.js";

/**
 * When and how long to wait before retrying. Mirrors the Zyte API guidance:
 * generous waits for throttling (429, 503), short waits for temporary
 * failures (520, network errors), no retry for errors that need a changed
 * request. Exponential backoff with full jitter; capped so a call never
 * blocks forever.
 */
export interface RetryPolicy {
  readonly maxRetries: number;
  readonly throttleBaseDelayMs: number;
  readonly errorBaseDelayMs: number;
  readonly maxDelayMs: number;
}

export const DEFAULT_RETRY: RetryPolicy = Object.freeze({
  maxRetries: 5,
  throttleBaseDelayMs: 20_000,
  errorBaseDelayMs: 3_000,
  maxDelayMs: 120_000,
});

export const NO_RETRY: RetryPolicy = Object.freeze({ ...DEFAULT_RETRY, maxRetries: 0 });

/** Milliseconds to wait before retry number `retry` (1-based), or `undefined` to give up. */
export function retryDelay(
  policy: RetryPolicy,
  retry: number,
  error: ZyteError,
  random: () => number = Math.random,
): number | undefined {
  if (retry > policy.maxRetries) return undefined;
  let base: number;
  if (error instanceof ZyteApiError && error.retryable) {
    base = error.throttled ? policy.throttleBaseDelayMs : policy.errorBaseDelayMs;
  } else if (error instanceof ZyteTransportError) {
    base = policy.errorBaseDelayMs;
  } else {
    return undefined;
  }
  const ceiling = Math.min(policy.maxDelayMs, base * 2 ** (retry - 1));
  const floor = Math.min(base, ceiling);
  return floor + random() * (ceiling - floor);
}
