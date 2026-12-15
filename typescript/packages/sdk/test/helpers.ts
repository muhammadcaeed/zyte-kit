import { readFileSync } from "node:fs";

const FIXTURES = new URL("../../../../fixtures/responses/", import.meta.url);

export const FAKE_KEY = "test-key-0123456789abcdef";

/** Load one of the response bodies shared with the Python tests. */
export function fixture(name: string): Record<string, unknown> {
  return JSON.parse(readFileSync(new URL(`${name}.json`, FIXTURES), "utf8")) as Record<
    string,
    unknown
  >;
}

export function fixtureResponse(name: string): Response {
  const body = fixture(name);
  const status = name.startsWith("error-") ? Number(body.status) : 200;
  return Response.json(body, { status });
}

export interface Recorded {
  readonly fetch: typeof fetch;
  readonly requests: { headers: Headers; body: Record<string, unknown> }[];
}

/** A fake fetch that records requests and answers through `handler`. */
export function fakeFetch(
  handler: (body: Record<string, unknown>) => Response | Promise<Response>,
): Recorded {
  const requests: Recorded["requests"] = [];
  const fetch = async (_input: string | URL | Request, init?: RequestInit): Promise<Response> => {
    const body = JSON.parse(typeof init?.body === "string" ? init.body : "{}") as Record<
      string,
      unknown
    >;
    requests.push({ headers: new Headers(init?.headers), body });
    return handler(body);
  };
  return { fetch, requests };
}

/** Answer each call with the next named fixture. */
export function inOrder(...names: string[]): Recorded {
  return fakeFetch(() => {
    const name = names.shift();
    if (name === undefined) throw new Error("unexpected extra request");
    return fixtureResponse(name);
  });
}
