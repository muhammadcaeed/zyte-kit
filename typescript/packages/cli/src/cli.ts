/**
 * `zkit`: fetch one page or a batch of pages through the Zyte API.
 *
 * Same commands, options, output and exit codes as the Python `zkit`
 * (see docs/cli.md), so scripts work with either install.
 */
import { createReadStream } from "node:fs";
import { writeFile } from "node:fs/promises";
import { createInterface } from "node:readline";
import type { Readable } from "node:stream";
import { parseArgs } from "node:util";

import {
  InvalidRequestError,
  ZyteApiError,
  ZyteError,
  type ExtractRequest,
  type ExtractResult,
  type ZyteClient,
} from "zyte-kit";

export const EXIT_OK = 0;
export const EXIT_API_ERROR = 1;
export const EXIT_USAGE = 2;

/** What each output option asks the API for, and how to print the answer. */
const OUTPUTS = {
  markdown: { fields: { markdown: true }, pick: (r: ExtractResult) => r.markdown },
  html: { fields: { browserHtml: true }, pick: (r: ExtractResult) => r.browserHtml },
  body: { fields: { httpResponseBody: true }, pick: (r: ExtractResult) => r.httpResponseBody },
  product: { fields: { product: true }, pick: (r: ExtractResult) => r.product },
  article: { fields: { article: true }, pick: (r: ExtractResult) => r.article },
  screenshot: { fields: { screenshot: true }, pick: (r: ExtractResult) => r.screenshot },
} as const;
type Output = keyof typeof OUTPUTS;

export const USAGE = `Usage:
  zkit extract URL [options]     fetch one URL
  zkit batch FILE|- [options]    fetch many URLs, write JSON Lines to stdout

Options:
  -o, --output TYPE      ${Object.keys(OUTPUTS).join(" | ")} (default: markdown)
      --geolocation CC   country code, for example US or DE
      --extra JSON       more Zyte API request fields as a JSON object
      --json             (extract) print the full API response
      --save FILE        (extract) write the output to FILE instead of stdout
      --force            (extract) allow --save to overwrite
  -c, --concurrency N    (batch) requests in flight, default 10

Reads the API key from ZYTE_API_KEY.`;

export interface Io {
  readonly stdout: { write(chunk: string | Uint8Array): unknown; readonly isTTY?: boolean };
  readonly stderr: { write(chunk: string): unknown };
  readonly stdin: Readable;
  readonly createClient: () => ZyteClient;
}

class UsageError extends Error {}

export async function main(argv: readonly string[], io: Io): Promise<number> {
  const fail = (message: string): void => {
    io.stderr.write(`zkit: ${message}\n`);
  };
  try {
    const { values, positionals } = parseArgs({
      args: [...argv],
      allowPositionals: true,
      options: {
        output: { type: "string", short: "o", default: "markdown" },
        geolocation: { type: "string" },
        extra: { type: "string" },
        json: { type: "boolean", default: false },
        save: { type: "string" },
        force: { type: "boolean", default: false },
        concurrency: { type: "string", short: "c", default: "10" },
        help: { type: "boolean", short: "h", default: false },
      },
    });
    const [command, target, ...rest] = positionals;
    if (values.help) {
      io.stdout.write(`${USAGE}\n`);
      return EXIT_OK;
    }
    if (!target || rest.length > 0 || (command !== "extract" && command !== "batch")) {
      throw new UsageError(USAGE);
    }
    if (!(values.output in OUTPUTS)) {
      throw new UsageError(`--output must be one of: ${Object.keys(OUTPUTS).join(", ")}`);
    }
    const options: RequestOptions = {
      output: values.output as Output,
      geolocation: values.geolocation,
      extra: values.extra === undefined ? {} : parseObject(values.extra, "--extra"),
    };

    if (command === "extract") {
      return await extract(io, target, options, values);
    }
    const concurrency = Number(values.concurrency);
    if (!Number.isInteger(concurrency) || concurrency < 1) {
      throw new UsageError("--concurrency must be a positive integer");
    }
    return await batch(io, target, options, concurrency);
  } catch (error) {
    if (error instanceof UsageError || error instanceof TypeError) {
      fail(error.message); // parseArgs reports unknown options as TypeError
      return EXIT_USAGE;
    }
    if (error instanceof InvalidRequestError) {
      fail(`invalid input: ${error.message}`);
      return EXIT_USAGE;
    }
    if (error instanceof ZyteError) {
      fail(error.message);
      return EXIT_API_ERROR;
    }
    const code = (error as NodeJS.ErrnoException).code;
    if (code === "EEXIST") {
      fail("file exists; pass --force to overwrite");
      return EXIT_USAGE;
    }
    if (code === "ENOENT" || code === "EACCES") {
      fail((error as Error).message);
      return EXIT_USAGE;
    }
    throw error;
  }
}

interface RequestOptions {
  readonly output: Output;
  readonly geolocation: string | undefined;
  readonly extra: Record<string, unknown>;
}

/** Merge, lowest priority first: output option, --geolocation, --extra, the line itself. */
function buildRequest(options: RequestOptions, base: ExtractRequest): ExtractRequest {
  return {
    ...OUTPUTS[options.output].fields,
    ...(options.geolocation ? { geolocation: options.geolocation } : {}),
    ...options.extra,
    ...base,
  };
}

async function extract(
  io: Io,
  url: string,
  options: RequestOptions,
  flags: { json: boolean; save?: string | undefined; force: boolean },
): Promise<number> {
  const result = await io.createClient().extract(buildRequest(options, { url }));
  const value = flags.json ? result.raw : OUTPUTS[options.output].pick(result);
  const data = value instanceof Uint8Array ? value : asText(value);

  if (flags.save) {
    await writeFile(flags.save, data, { flag: flags.force ? "w" : "wx" });
  } else if (value instanceof Uint8Array && io.stdout.isTTY) {
    throw new UsageError(
      `refusing to print binary ${options.output} to a terminal; use --save FILE`,
    );
  } else {
    io.stdout.write(data);
  }
  return EXIT_OK;
}

async function batch(
  io: Io,
  source: string,
  options: RequestOptions,
  concurrency: number,
): Promise<number> {
  const input = source === "-" ? io.stdin : createReadStream(source, "utf8");
  let succeeded = 0;
  let failed = 0;
  const requests = mapAsync(readRequests(input), (line) => buildRequest(options, line));
  for await (const outcome of io.createClient().extractMany(requests, { concurrency })) {
    const record = outcome.ok
      ? { url: outcome.request.url, ok: true, result: outcome.result.raw }
      : { url: outcome.request.url, ok: false, error: errorRecord(outcome.error) };
    if (outcome.ok) succeeded++;
    else failed++;
    io.stdout.write(`${JSON.stringify(record)}\n`);
  }
  io.stderr.write(`zkit: ${String(succeeded)} succeeded, ${String(failed)} failed\n`);
  return failed === 0 ? EXIT_OK : EXIT_API_ERROR;
}

async function* readRequests(input: Readable): AsyncGenerator<ExtractRequest> {
  let number = 0;
  for await (const raw of createInterface({ input, crlfDelay: Infinity })) {
    number++;
    const line = raw.trim();
    if (line === "" || line.startsWith("#")) continue;
    if (!line.startsWith("{")) {
      yield { url: line };
      continue;
    }
    const value = parseObject(line, `line ${String(number)}`, InvalidRequestError);
    yield value as ExtractRequest;
  }
}

async function* mapAsync<T, U>(items: AsyncIterable<T>, fn: (item: T) => U): AsyncGenerator<U> {
  for await (const item of items) yield fn(item);
}

function parseObject(
  text: string,
  label: string,
  ErrorType: new (message: string) => Error = UsageError,
): Record<string, unknown> {
  let value: unknown;
  try {
    value = JSON.parse(text);
  } catch (error) {
    throw new ErrorType(`${label}: not valid JSON (${(error as Error).message})`);
  }
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new ErrorType(`${label}: expected a JSON object`);
  }
  return value as Record<string, unknown>;
}

function errorRecord(error: ZyteError): Record<string, unknown> {
  if (!(error instanceof ZyteApiError)) return { message: error.message };
  const { message, status, type, title, detail } = error;
  return { message, status, type, title, detail };
}

function asText(value: unknown): string {
  if (value === undefined || value === null) return "";
  if (typeof value === "string") return value.endsWith("\n") ? value : `${value}\n`;
  return `${JSON.stringify(value, null, 2)}\n`;
}
