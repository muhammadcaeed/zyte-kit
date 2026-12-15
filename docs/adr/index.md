# Design decisions

Short records of the choices someone could reasonably question, each with the
context, the decision and what it costs. Format: one page, plain words.

| # | Decision |
| --- | --- |
| [0001](0001-monorepo-shared-fixtures.md) | One repo, two toolchains, one set of test fixtures |
| [0002](0002-pass-the-request-through.md) | Pass the API request through; type only the result |
| [0003](0003-retry-policy.md) | Retry by error class, with jitter and a hard cap |
| [0004](0004-minimal-dependencies.md) | Standard library first; one runtime dependency in Python, none in Node |
| [0005](0005-mcp-server-design.md) | Four read-only MCP tools, web content marked untrusted |
| [0006](0006-loaders-not-tools.md) | Framework packages are loaders; agent tools go through MCP |
| [0007](0007-export-format.md) | Export gzipped JSON Lines to object storage, write-once |
| [0008](0008-supply-chain.md) | Treat the supply chain as part of the product |
