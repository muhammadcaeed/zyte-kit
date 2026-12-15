# 0005. Four read-only MCP tools, web content marked untrusted

**Status:** accepted

## Context

An MCP server is read by a model, not a person. Models choose tools from short
descriptions, have limited context, and can be steered by text inside the
pages they read (prompt injection).

## Decision

- **Few, sharp tools:** `fetch_page`, `extract_product`, `extract_article`,
  `screenshot`. Each maps to one API request. A tool with every API option
  would be powerful and rarely used well.
- **Read-only annotations** on every tool, so clients can allow them without
  a prompt each time.
- **Untrusted by label:** the server instructions and each description say
  page content is data, not instructions.
- **Bounded output:** text is truncated to `max_chars` (default 20 000, at
  most 200 000) with a note saying how much was cut.
- **Errors as tool errors:** API failures come back as readable tool errors
  ("429 ..."), so the agent can adapt. Unexpected exceptions are not exposed.
- The server is built by `create_server(client)`, so tests inject a client
  with a fake transport and call the tools through the real MCP protocol.

## Consequences

- Agents use the tools reliably; power users who need every option use the
  SDK or CLI.
- Labelling reduces prompt-injection risk but cannot remove it. The docs say
  so plainly.
