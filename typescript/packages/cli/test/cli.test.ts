import { mkdtemp, readFile, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { Readable } from "node:stream";

import { beforeEach, describe, expect, it } from "vitest";
import { NO_RETRY, ZyteClient } from "zyte-kit";

import { fakeFetch, FAKE_KEY, fixtureResponse } from "../../sdk/test/helpers.js";
import { main, type Io } from "../src/cli.js";

const BY_FIELD: Record<string, string> = {
  markdown: "markdown",
  product: "product",
  browserHtml: "browser-html",
  screenshot: "screenshot",
};

function harness(stdinText = "") {
  const out: (string | Uint8Array)[] = [];
  const err: string[] = [];
  const recorded = fakeFetch((body) => {
    if (String(body.url).includes("fail")) return fixtureResponse("error-400");
    const field = Object.keys(BY_FIELD).find((key) => body[key] === true) ?? "markdown";
    return fixtureResponse(BY_FIELD[field] ?? "markdown");
  });
  const io: Io = {
    stdout: { write: (chunk: string | Uint8Array) => out.push(chunk) },
    stderr: { write: (chunk: string) => err.push(chunk) },
    stdin: Readable.from([stdinText]),
    createClient: () =>
      new ZyteClient({ apiKey: FAKE_KEY, fetch: recorded.fetch, retry: NO_RETRY }),
  };
  return {
    io,
    requests: recorded.requests,
    stdout: () => out.map((c) => (typeof c === "string" ? c : Buffer.from(c).toString())).join(""),
    stderr: () => err.join(""),
  };
}

let dir: string;
beforeEach(async () => {
  dir = await mkdtemp(join(tmpdir(), "zkit-"));
});

describe("zkit extract", () => {
  it("prints markdown by default", async () => {
    const h = harness();
    expect(await main(["extract", "https://books.toscrape.com/"], h.io)).toBe(0);
    expect(h.stdout()).toMatch(/^# All products/);
    expect(h.requests[0]?.body).toEqual({ markdown: true, url: "https://books.toscrape.com/" });
  });

  it("prints structured output as JSON", async () => {
    const h = harness();
    expect(await main(["extract", "https://x.com/", "-o", "product"], h.io)).toBe(0);
    expect(JSON.parse(h.stdout())).toMatchObject({ currency: "GBP" });
  });

  it("merges request options", async () => {
    const h = harness();
    const argv = [
      "extract",
      "https://x.com/",
      "--geolocation",
      "DE",
      "--extra",
      '{"javascript":false}',
    ];
    expect(await main(argv, h.io)).toBe(0);
    expect(h.requests[0]?.body).toEqual({
      markdown: true,
      geolocation: "DE",
      javascript: false,
      url: "https://x.com/",
    });
  });

  it("saves binary output and never overwrites silently", async () => {
    const target = join(dir, "page.png");
    const argv = ["extract", "https://x.com/", "-o", "screenshot", "--save", target];
    expect(await main(argv, harness().io)).toBe(0);
    expect((await readFile(target)).subarray(1, 4).toString()).toBe("PNG");
    expect(await main(argv, harness().io)).toBe(2);
    expect(await main([...argv, "--force"], harness().io)).toBe(0);
  });

  it("refuses to print binary to a terminal", async () => {
    const h = harness();
    const io = { ...h.io, stdout: { ...h.io.stdout, isTTY: true } };
    expect(await main(["extract", "https://x.com/", "-o", "screenshot"], io)).toBe(2);
  });

  it.each([
    [["extract", "ftp://x.com"], /invalid input/],
    [["extract"], /Usage/],
    [["nope", "x"], /Usage/],
    [["extract", "https://x.com/", "--bogus"], /Unknown option/],
    [["extract", "https://x.com/", "-o", "pdf"], /--output must be one of/],
    [["extract", "https://x.com/", "--extra", "[1]"], /JSON object/],
  ])("treats %j as a usage error", async (argv, message) => {
    const h = harness();
    expect(await main(argv, h.io)).toBe(2);
    expect(h.stderr()).toMatch(message);
    expect(h.requests).toHaveLength(0);
  });

  it("exits 1 on API errors without leaking the key", async () => {
    const h = harness();
    expect(await main(["extract", "https://x.com/fail"], h.io)).toBe(1);
    expect(h.stderr()).toContain("400 Invalid request");
    expect(h.stderr()).not.toContain(FAKE_KEY);
  });
});

describe("zkit batch", () => {
  const input = [
    "# comments and blank lines are skipped",
    "",
    "https://books.toscrape.com/",
    '{"url": "https://books.toscrape.com/p", "product": true, "markdown": false}',
    "https://x.com/fail",
  ].join("\n");

  it.each([["file"], ["stdin"]])("writes one JSON line per input from %s", async (from) => {
    const h = harness(input);
    const source = join(dir, "urls.txt");
    await writeFile(source, input);
    expect(await main(["batch", from === "stdin" ? "-" : source, "-c", "2"], h.io)).toBe(1);

    const records = new Map(
      h
        .stdout()
        .trim()
        .split("\n")
        .map((line) => JSON.parse(line) as { url: string; ok: boolean } & Record<string, never>)
        .map((r) => [r.url, r]),
    );
    expect(records.get("https://books.toscrape.com/")).toMatchObject({ ok: true });
    expect(records.get("https://books.toscrape.com/p")).toMatchObject({
      result: { product: { name: "A Light in the Attic" } },
    });
    expect(records.get("https://x.com/fail")).toMatchObject({
      ok: false,
      error: { type: "/request/invalid" },
    });
    expect(h.stderr()).toContain("2 succeeded, 1 failed");
  });

  it("rejects a malformed JSON line", async () => {
    const h = harness('{"url": \n');
    expect(await main(["batch", "-"], h.io)).toBe(2);
  });

  it("reports a missing input file", async () => {
    const h = harness();
    expect(await main(["batch", join(dir, "missing.txt")], h.io)).toBe(2);
    expect(h.stderr()).toContain("ENOENT");
  });
});
