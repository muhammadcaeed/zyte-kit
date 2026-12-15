# Architecture

## Layers

Two SDKs do the network work. Everything else is an adapter that turns its
own world (a terminal, an agent, a RAG framework, a warehouse) into SDK calls.

```mermaid
flowchart TB
    subgraph adapters[Adapters: thin, no HTTP code]
        cli[CLI<br/>Python + npm]
        mcp[MCP server]
        lc[LangChain loader]
        li[LlamaIndex reader]
        ex[Export]
    end
    subgraph core[SDKs: the only code that talks HTTP]
        sdk[zyte_kit<br/>Python]
        ts[zyte-kit<br/>TypeScript]
    end
    fx[(Shared fixtures)]
    cli --> sdk & ts
    mcp & lc & li & ex --> sdk
    fx -. tests .-> sdk & ts & cli & mcp & lc & li & ex
    sdk & ts -->|HTTPS| api[(Zyte API)]
```

Each SDK file has one job, and the two languages use the same split:

| Concern | Python | TypeScript |
| --- | --- | --- |
| Input checks | `_validation.py` | `validation.ts` |
| Error types | `_errors.py` | `errors.ts` |
| When to retry, how long to wait | `_retry.py` | `retry.ts` |
| Typed accessors over the raw response | `_result.py` | `result.ts` |
| HTTP loop and batching | `_client.py` | `client.ts` |

## One request

```mermaid
sequenceDiagram
    autonumber
    participant C as Caller
    participant S as SDK
    participant A as Zyte API
    C->>S: extract({url, markdown: true})
    S->>S: validate URL (scheme, host, length, no credentials)
    loop until success or the policy gives up
        S->>A: POST /v1/extract (Basic auth, timeout)
        alt 200
            A-->>S: JSON result
            S-->>C: ExtractResult
        else 429 / 503 throttled
            A-->>S: error body
            S->>S: wait 20 s, 40 s, ... (max 120 s)
        else 500 / 520 / network error
            A-->>S: error or nothing
            S->>S: wait 3 s, 6 s, ...
        else 400 / 401 / 422 ...
            A-->>S: error body
            S-->>C: raise ZyteApiError (no retry)
        end
    end
```

Every wait is random between the base and the current ceiling, so many
clients that fail together do not retry together. After five retries the last
error is raised. See [ADR 0003](adr/0003-retry-policy.md).

## Many requests

```mermaid
flowchart LR
    src[Requests<br/>iterable, pulled lazily] --> gate{In flight < N?}
    gate -->|yes| run[extract with retries]
    gate -->|no| wait[Wait for the first to finish]
    wait --> gate
    run --> out[Outcome: result or error]
    out --> caller[Caller, in completion order]
```

`extract_many` / `extractMany` keep at most `concurrency` requests running.
Requests are pulled from the input only when there is room, so a generator
over ten million URLs uses constant memory. A failure becomes an outcome
instead of an exception. Stopping early cancels what is still running.

## Errors

```mermaid
classDiagram
    ZyteError <|-- InvalidRequestError
    ZyteError <|-- ZyteTransportError
    ZyteError <|-- ZyteApiError
    class ZyteError
    class InvalidRequestError{
        rejected before sending
    }
    class ZyteTransportError{
        DNS, TLS, reset, timeout
        retryable
    }
    class ZyteApiError{
        status
        type
        title
        detail
        retryable
        throttled
    }
```

Catch `ZyteError` to catch everything this toolkit raises. Branch on
`ZyteApiError.type` (for example `/limits/over-user-limit`) rather than on
message text.

## Tests without the network

```mermaid
flowchart LR
    fx[fixtures/responses/*.json] --> pyt[Python tests<br/>httpx.MockTransport]
    fx --> tst[TypeScript tests<br/>injected fetch]
    pyt --> same{Same inputs,<br/>same expected behaviour}
    tst --> same
```

Both SDKs are tested against the same recorded API responses, so a change in
one language that the other does not match shows up as a failing test. No test
needs a real API key.
