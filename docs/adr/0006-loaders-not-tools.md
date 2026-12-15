# 0006. Framework packages are loaders; agent tools go through MCP

**Status:** accepted

## Context

LangChain and LlamaIndex can use web access in two ways: loading documents
for retrieval (RAG), and giving an agent a tool to call. Both frameworks can
now use MCP servers as tools through official adapters.

## Decision

- `zyte-kit-langchain` and `zyte-kit-llamaindex` provide document loaders
  only, because that is where framework-specific code adds value (Document
  types, sync and async loading, stable ids).
- Agent tools come from the [MCP server](../mcp.md), used through
  `langchain-mcp-adapters` or LlamaIndex's MCP tool spec.

```mermaid
flowchart LR
    subgraph RAG
        L[ZyteLoader / ZyteReader] --> SDK
    end
    subgraph Agents
        LC[LangChain agent] --> AD[MCP adapter] --> MCP[zyte-kit-mcp]
        CD[Claude, Cursor] --> MCP
    end
    MCP --> SDK[Python SDK]
```

## Consequences

- One tool implementation, tested once, used by every agent framework.
- One more process for framework agents (the MCP server). For an in-process
  tool, a few lines around the SDK are enough.
