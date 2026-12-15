import { InvalidRequestError } from "./errors.js";

export const MAX_URL_LENGTH = 8192; // documented API limit
const LOCAL_HOSTS = new Set(["localhost", "127.0.0.1", "[::1]"]);

/** Reject URLs the API would refuse, or that could leak credentials. */
export function validateUrl(url: unknown): string {
  if (typeof url !== "string" || url === "") {
    throw new InvalidRequestError("'url' must be a non-empty string");
  }
  if (url.length > MAX_URL_LENGTH) {
    throw new InvalidRequestError(`'url' is longer than ${String(MAX_URL_LENGTH)} characters`);
  }
  const parsed = URL.parse(url);
  if (parsed === null || (parsed.protocol !== "http:" && parsed.protocol !== "https:")) {
    throw new InvalidRequestError("'url' must start with http:// or https://");
  }
  if (parsed.hostname === "") throw new InvalidRequestError("'url' has no host");
  if (parsed.username || parsed.password) {
    // Credentials in a URL end up in logs and third-party systems.
    throw new InvalidRequestError("'url' must not contain a username or password");
  }
  return url;
}

/** The API key travels in every request, so only allow TLS (or a local test server). */
export function validateEndpoint(endpoint: string): string {
  const parsed = URL.parse(endpoint);
  if (
    parsed?.protocol === "https:" ||
    (parsed?.protocol === "http:" && LOCAL_HOSTS.has(parsed.hostname))
  ) {
    return endpoint;
  }
  throw new InvalidRequestError("endpoint must use https:// (plain http is allowed for localhost)");
}
