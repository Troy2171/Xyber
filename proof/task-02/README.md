OB1 tools confirmed active in Claude Code CLI on 2026-05-13. All four tools tested.

## Configuration

- **AI Client**: Claude Code CLI
- **Supabase Project**: `jhdxdozxmxbfcvnskvgz`
- **MCP Endpoint**: `https://jhdxdozxmxbfcvnskvgz.supabase.co/functions/v1/open-brain-mcp`
- **Transport**: HTTP (Streamable HTTP / MCP over HTTP)

## MCP Server Added

```
claude mcp add --transport http open-brain-mcp \
  "https://jhdxdozxmxbfcvnskvgz.supabase.co/functions/v1/open-brain-mcp?key=<MCP_ACCESS_KEY>"
```

## Tools Confirmed

| Tool | Status | Notes |
|---|---|---|
| `stats` | ✓ | Returns total thought count and date range |
| `recent_thoughts` | ✓ | Returns last N stored thoughts |
| `capture` | ✓ | Captured: "Task 2 of cici-ai cohort complete." |
| `search` | ✓ | Search for "task" returned the captured entry |
