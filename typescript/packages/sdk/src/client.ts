import { setTimeout as sleep } from "node:timers/promises";

import { ZyteApiError, ZyteError, ZyteTransportError } from "./errors.js";
import { ExtractResult } from "./result.js";
import { DEFAULT_RETRY, retryDelay, type RetryPolicy } from "./retry.js";
import { validateEndpoint, validateUrl } from "./validation.js";

export const API_URL = "https://api.zyte.com/v1/extract";
export const API_KEY_ENV_VAR = "ZYTE_API_KEY";
export const VERSION = "0.1.0"; // kept equal to package.json by a test

/** A Zyte API request body, exactly as documented by the API (camelCase fields). */
export type ExtractRequest = Readonly<{ url: string } & Record<string, unknown>>;

export type Outcome =
  | { readonly request: ExtractRequest; readonly ok: true; readonly result: ExtractResult }
  | { readonly request: ExtractRequest; readonly ok: false; readonly error: ZyteError };

export interface ZyteClientOptions {
  /** Defaults to the ZYTE_API_KEY environment variable. */
  readonly apiKey?: string;
  readonly endpoint?: string;
  /** Per attempt. Browser rendering can be slow, hence the generous default. */
  readonly timeoutMs?: number;
  readonly retry?: RetryPolicy;
  /** Injected in tests; defaults to the global fetch. */
  readonly fetch?: typeof fetch;
}

/**
 * Zyte API client.
 *
 * ```ts
 * const client = new ZyteClient(); // reads ZYTE_API_KEY
 * const page = await client.extract({ url: "https://example.com", markdown: true });
 * console.log(page.markdown);
 * ```
 *
 * Transient failures are retried according to `retry`. Anything else throws
 * a subclass of `ZyteError`.
 */
export class ZyteClient {
  // A true private field: invisible to console.log, util.inspect and JSON.stringify.
  readonly #authorization: string;
  readonly #endpoint: string;
  readonly #timeoutMs: number;
  readonly #retry: RetryPolicy;
  readonly #fetch: typeof fetch;

  constructor(options: ZyteClientOptions = {}) {
    const key = (options.apiKey ?? process.env[API_KEY_ENV_VAR] ?? "").trim();
    if (!key) throw new ZyteError(`No API key: pass apiKey or set ${API_KEY_ENV_VAR}`);
    this.#authorization = `Basic ${Buffer.from(`${key}:`).toString("base64")}`;
    this.#endpoint = validateEndpoint(options.endpoint ?? API_URL);
    this.#timeoutMs = options.timeoutMs ?? 180_000;
    this.#retry = options.retry ?? DEFAULT_RETRY;
    this.#fetch = options.fetch ?? fetch;
  }

  async extract(
    request: ExtractRequest,
    options: { signal?: AbortSignal } = {},
  ): Promise<ExtractResult> {
    validateUrl(request.url);
    const body = JSON.stringify(request);
    for (let attempt = 1; ; attempt++) {
      try {
        return await this.#send(body, options.signal);
      } catch (error) {
        if (!(error instanceof ZyteApiError || error instanceof ZyteTransportError)) throw error;
        const delay = retryDelay(this.#retry, attempt, error);
        if (delay === undefined) throw error;
        await sleep(delay, undefined, { signal: options.signal });
      }
    }
  }

  /**
   * Run many requests with at most `concurrency` in flight. Yields outcomes in
   * completion order; one failure never stops the batch. Requests are pulled
   * lazily, and stopping early (break/return) aborts what is still running.
   */
  async *extractMany(
    requests: Iterable<ExtractRequest> | AsyncIterable<ExtractRequest>,
    { concurrency = 10 }: { concurrency?: number } = {},
  ): AsyncGenerator<Outcome, void, undefined> {
    if (!Number.isInteger(concurrency) || concurrency < 1) {
      throw new RangeError("concurrency must be a positive integer");
    }
    const controller = new AbortController();
    const pending = new Map<number, Promise<[number, Outcome]>>();
    const run = async (id: number, request: ExtractRequest): Promise<[number, Outcome]> => {
      try {
        const result = await this.extract(request, { signal: controller.signal });
        return [id, { request, ok: true, result }];
      } catch (error) {
        if (error instanceof ZyteError) return [id, { request, ok: false, error }];
        throw error;
      }
    };
    const next = async (): Promise<Outcome> => {
      const [id, outcome] = await Promise.race(pending.values());
      pending.delete(id);
      return outcome;
    };

    try {
      let id = 0;
      for await (const request of requests) {
        pending.set(id, run(id, request));
        id++;
        if (pending.size >= concurrency) yield await next();
      }
      while (pending.size > 0) yield await next();
    } finally {
      // The caller stopped early: cancel in-flight requests and ignore how they end.
      controller.abort();
      for (const promise of pending.values()) promise.catch(() => undefined);
    }
  }

  async #send(body: string, signal: AbortSignal | undefined): Promise<ExtractResult> {
    const timeout = AbortSignal.timeout(this.#timeoutMs);
    let response: Response;
    try {
      response = await this.#fetch(this.#endpoint, {
        method: "POST",
        headers: {
          Authorization: this.#authorization,
          "Content-Type": "application/json",
          "User-Agent": `zyte-kit-js/${VERSION}`,
        },
        body,
        signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
      });
    } catch (error) {
      if (signal?.aborted) throw error; // the caller cancelled: do not retry
      const reason = error instanceof Error ? `${error.name}: ${error.message}` : String(error);
      throw new ZyteTransportError(reason, { cause: error });
    }
    const json: unknown = await response.json().catch(() => undefined);
    if (response.status === 200 && typeof json === "object" && json !== null) {
      return new ExtractResult(json as Record<string, unknown>);
    }
    throw ZyteApiError.fromBody(response.status, json);
  }
}
