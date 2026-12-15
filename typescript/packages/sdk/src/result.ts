/** A successful API response. `raw` is exactly what the API returned. */
export class ExtractResult {
  constructor(readonly raw: Readonly<Record<string, unknown>>) {}

  get url(): string {
    return String(this.raw.url);
  }

  /** The target website's status code (not the API's). */
  get statusCode(): number | undefined {
    return typeof this.raw.statusCode === "number" ? this.raw.statusCode : undefined;
  }

  get markdown(): string | undefined {
    return this.#string("markdown");
  }

  get browserHtml(): string | undefined {
    return this.#string("browserHtml");
  }

  get httpResponseBody(): Uint8Array | undefined {
    return this.#bytes("httpResponseBody");
  }

  get screenshot(): Uint8Array | undefined {
    return this.#bytes("screenshot");
  }

  get product(): Readonly<Record<string, unknown>> | undefined {
    return this.#object("product");
  }

  get article(): Readonly<Record<string, unknown>> | undefined {
    return this.#object("article");
  }

  #string(key: string): string | undefined {
    const value = this.raw[key];
    return typeof value === "string" ? value : undefined;
  }

  #bytes(key: string): Uint8Array | undefined {
    const value = this.#string(key);
    return value === undefined ? undefined : Uint8Array.from(Buffer.from(value, "base64"));
  }

  #object(key: string): Readonly<Record<string, unknown>> | undefined {
    const value = this.raw[key];
    return typeof value === "object" && value !== null
      ? (value as Record<string, unknown>)
      : undefined;
  }
}
