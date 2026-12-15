import { readFileSync } from "node:fs";
import { inspect } from "node:util";

import { afterEach, beforeEach, describe, expect, it } from "vitest";

import {
  API_URL,
  ExtractResult,
  InvalidRequestError,
  NO_RETRY,
  VERSION,
  ZyteApiError,
  ZyteClient,
  ZyteError,
  ZyteTransportError,
  type RetryPolicy,
} from "../src/index.js";
import { FAKE_KEY, fakeFetch, inOrder } from "./helpers.js";

const INSTANT_RETRY: RetryPolicy = {
  maxRetries: 3,
  throttleBaseDelayMs: 0,
  errorBaseDelayMs: 0,
  maxDelayMs: 0,
};
const URL_ = "https://books.toscrape.com/";

beforeEach(() => {
  process.env.ZYTE_API_KEY = FAKE_KEY;
});
afterEach(() => {
  delete process.env.ZYTE_API_KEY;
});

describe("configuration", () => {
  it("reads the key from the environment and sends it as basic auth", async () => {
    const recorded = inOrder("markdown");
    await new ZyteClient({ fetch: recorded.fetch }).extract({ url: URL_, markdown: true });
    const expected = `Basic ${Buffer.from(`${FAKE_KEY}:`).toString("base64")}`;
    expect(recorded.requests[0]?.headers.get("authorization")).toBe(expected);
    expect(recorded.requests[0]?.headers.get("user-agent")).toBe(`zyte-kit-js/${VERSION}`);
  });

  it("fails fast without a key", () => {
    delete process.env.ZYTE_API_KEY;
    expect(() => new ZyteClient()).toThrow(/ZYTE_API_KEY/);
    expect(() => new ZyteClient({ apiKey: "  " })).toThrow(ZyteError);
  });

  it("never exposes the key through inspect or JSON", () => {
    const client = new ZyteClient();
    expect(inspect(client, { showHidden: true, depth: 5 })).not.toContain(FAKE_KEY);
    expect(JSON.stringify(client)).not.toContain(FAKE_KEY);
  });

  it.each(["http://api.example.com/v1/extract", "ftp://x"])("refuses endpoint %s", (endpoint) => {
    expect(() => new ZyteClient({ endpoint })).toThrow(InvalidRequestError);
  });

  it("allows plain http for localhost", () => {
    expect(() => new ZyteClient({ endpoint: "http://localhost:8080/v1/extract" })).not.toThrow();
  });

  it("keeps VERSION equal to package.json", () => {
    const pkg = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf8")) as {
      version: string;
    };
    expect(VERSION).toBe(pkg.version);
  });
});

describe("extract", () => {
  it("posts the request body unchanged", async () => {
    const recorded = fakeFetch(() => Response.json({ url: URL_, statusCode: 200 }));
    const request = { url: URL_, markdown: true, geolocation: "DE" };
    await new ZyteClient({ fetch: recorded.fetch }).extract(request);
    expect(recorded.requests[0]?.body).toEqual(request);
  });

  it("decodes typed fields", async () => {
    const client = new ZyteClient({
      fetch: inOrder("markdown", "http-body", "screenshot", "product").fetch,
    });
    expect((await client.extract({ url: URL_ })).markdown).toMatch(/^# All products/);
    const body = (await client.extract({ url: URL_ })).httpResponseBody;
    expect(Buffer.from(body ?? []).toString()).toBe("<html><body><h1>Hello</h1></body></html>");
    const png = (await client.extract({ url: URL_ })).screenshot;
    expect(Buffer.from(png ?? []).subarray(0, 4)).toEqual(Buffer.from([0x89, 0x50, 0x4e, 0x47]));
    const product = await client.extract({ url: URL_ });
    expect(product.product?.name).toBe("A Light in the Attic");
    expect(product.statusCode).toBe(200);
    expect(product.browserHtml).toBeUndefined();
  });

  it.each([
    "",
    "books.toscrape.com",
    "ftp://books.toscrape.com/",
    "https://user:secret@books.toscrape.com/",
    `https://example.com/${"a".repeat(8192)}`,
  ])("rejects %j without calling the API", async (url) => {
    const recorded = inOrder();
    const client = new ZyteClient({ fetch: recorded.fetch });
    await expect(client.extract({ url })).rejects.toBeInstanceOf(InvalidRequestError);
    expect(recorded.requests).toHaveLength(0);
  });

  it("calls the documented endpoint", async () => {
    let target = "";
    const fetch = ((input: string) => {
      target = input;
      return Promise.resolve(Response.json({ url: URL_ }));
    }) as unknown as typeof globalThis.fetch;
    await new ZyteClient({ fetch }).extract({ url: URL_ });
    expect(target).toBe(API_URL);
  });
});

describe("errors and retries", () => {
  it.each([
    ["error-400", 400],
    ["error-401", 401],
  ])("does not retry %s", async (name, status) => {
    const recorded = inOrder(name);
    const client = new ZyteClient({ fetch: recorded.fetch, retry: INSTANT_RETRY });
    const error = await client.extract({ url: URL_ }).catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ZyteApiError);
    expect((error as ZyteApiError).status).toBe(status);
    expect((error as ZyteApiError).retryable).toBe(false);
    expect(recorded.requests).toHaveLength(1);
  });

  it("retries throttling and temporary errors, then succeeds", async () => {
    const recorded = inOrder("error-429", "error-520", "markdown");
    const client = new ZyteClient({ fetch: recorded.fetch, retry: INSTANT_RETRY });
    expect((await client.extract({ url: URL_ })).markdown).toBeDefined();
    expect(recorded.requests).toHaveLength(3);
  });

  it("gives up after maxRetries", async () => {
    const recorded = inOrder(...Array<string>(10).fill("error-520"));
    const client = new ZyteClient({ fetch: recorded.fetch, retry: INSTANT_RETRY });
    await expect(client.extract({ url: URL_ })).rejects.toBeInstanceOf(ZyteApiError);
    expect(recorded.requests).toHaveLength(INSTANT_RETRY.maxRetries + 1);
  });

  it("wraps network failures and retries them", async () => {
    let calls = 0;
    const fetch = (() => {
      calls++;
      return Promise.reject(new TypeError("fetch failed"));
    }) as typeof globalThis.fetch;
    const client = new ZyteClient({ fetch, retry: INSTANT_RETRY });
    await expect(client.extract({ url: URL_ })).rejects.toThrow(ZyteTransportError);
    expect(calls).toBe(INSTANT_RETRY.maxRetries + 1);
  });

  it("handles a non-JSON error body", async () => {
    const fetch = fakeFetch(() => new Response("<html>Bad gateway</html>", { status: 502 })).fetch;
    const error = await new ZyteClient({ fetch, retry: NO_RETRY })
      .extract({ url: URL_ })
      .catch((e: unknown) => e as ZyteApiError);
    expect(error).toMatchObject({ status: 502, title: "Unexpected response" });
  });

  it("does not retry when the caller aborts", async () => {
    const controller = new AbortController();
    const recorded = fakeFetch(() => {
      controller.abort();
      throw new DOMException("aborted", "AbortError");
    });
    const client = new ZyteClient({ fetch: recorded.fetch, retry: INSTANT_RETRY });
    await expect(client.extract({ url: URL_ }, { signal: controller.signal })).rejects.toThrow(
      "aborted",
    );
    expect(recorded.requests).toHaveLength(1);
  });

  it("keeps the key out of error messages", async () => {
    const client = new ZyteClient({ fetch: inOrder("error-401").fetch, retry: NO_RETRY });
    const error = (await client.extract({ url: URL_ }).catch((e: unknown) => e)) as Error;
    expect(error.message).not.toContain(FAKE_KEY);
    expect(inspect(error)).not.toContain(FAKE_KEY);
  });
});

describe("extractMany", () => {
  it("bounds concurrency and yields errors instead of throwing", async () => {
    let inFlight = 0;
    let peak = 0;
    const recorded = fakeFetch(async (body) => {
      inFlight++;
      peak = Math.max(peak, inFlight);
      await new Promise((resolve) => setTimeout(resolve, 5));
      inFlight--;
      return Response.json(
        String(body.url).endsWith("/fail")
          ? { status: 400, title: "Invalid request" }
          : { url: body.url, markdown: "# ok" },
        { status: String(body.url).endsWith("/fail") ? 400 : 200 },
      );
    });
    const client = new ZyteClient({ fetch: recorded.fetch, retry: NO_RETRY });
    const urls = [...Array.from({ length: 20 }, (_, i) => `${URL_}${String(i)}`), `${URL_}fail`];

    const outcomes = [];
    for await (const outcome of client.extractMany(
      urls.map((url) => ({ url })),
      { concurrency: 4 },
    )) {
      outcomes.push(outcome);
    }

    expect(peak).toBe(4);
    expect(outcomes).toHaveLength(21);
    const failed = outcomes.filter((o) => !o.ok);
    expect(failed.map((o) => o.request.url)).toEqual([`${URL_}fail`]);
    expect(outcomes.filter((o) => o.ok && o.result instanceof ExtractResult)).toHaveLength(20);
  });

  it("aborts in-flight work when the caller stops early", async () => {
    let started = 0;
    const fetch = ((_: string, init: RequestInit) => {
      started++;
      return new Promise<Response>((resolve, reject) => {
        const timer = setTimeout(() => {
          resolve(Response.json({ url: URL_ }));
        }, 20);
        init.signal?.addEventListener("abort", () => {
          clearTimeout(timer);
          reject(new DOMException("aborted", "AbortError"));
        });
      });
    }) as unknown as typeof globalThis.fetch;
    const client = new ZyteClient({ fetch, retry: NO_RETRY });
    const requests = Array.from({ length: 100 }, (_, i) => ({ url: `${URL_}${String(i)}` }));

    for await (const outcome of client.extractMany(requests, { concurrency: 5 })) {
      expect(outcome.ok).toBe(true);
      break;
    }
    expect(started).toBeLessThan(10);
  });

  it("rejects a non-positive concurrency", async () => {
    const batch = new ZyteClient().extractMany([], { concurrency: 0 });
    await expect(batch.next()).rejects.toThrow(RangeError);
  });
});
