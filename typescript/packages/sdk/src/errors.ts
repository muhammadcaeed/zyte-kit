/** Status codes the Zyte API documents as safe to retry. */
export const THROTTLING_STATUSES: ReadonlySet<number> = new Set([429, 503]);
export const TEMPORARY_STATUSES: ReadonlySet<number> = new Set([500, 520]);

/** Base class for every error this package throws. */
export class ZyteError extends Error {
  override name = "ZyteError";
}

/** The request was rejected locally, before anything was sent. */
export class InvalidRequestError extends ZyteError {
  override name = "InvalidRequestError";
}

/** The API could not be reached: DNS, TLS, connection reset or timeout. */
export class ZyteTransportError extends ZyteError {
  override name = "ZyteTransportError";
}

/**
 * The API answered with a non-200 status. Fields mirror the API's error body,
 * so callers can branch on `type` (e.g. `/limits/over-user-limit`).
 */
export class ZyteApiError extends ZyteError {
  override name = "ZyteApiError";

  constructor(
    readonly status: number,
    readonly type: string,
    readonly title: string,
    readonly detail: string,
  ) {
    super(detail ? `${String(status)} ${title}: ${detail}` : `${String(status)} ${title}`);
  }

  get retryable(): boolean {
    return THROTTLING_STATUSES.has(this.status) || TEMPORARY_STATUSES.has(this.status);
  }

  get throttled(): boolean {
    return THROTTLING_STATUSES.has(this.status);
  }

  /** Build from a response body that may not be the JSON we expect. */
  static fromBody(status: number, body: unknown): ZyteApiError {
    const fields =
      typeof body === "object" && body !== null ? (body as Record<string, unknown>) : {};
    const text = (key: string, fallback = ""): string =>
      typeof fields[key] === "string" ? fields[key] : fallback;
    return new ZyteApiError(
      status,
      text("type"),
      text("title", "Unexpected response"),
      text("detail"),
    );
  }
}
