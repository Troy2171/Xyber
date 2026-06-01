"""
supabase_memory_node.py — LangGraph node for real Supabase pgvector memory retrieval.

Replaces the mock researcher_node with a live call to the open-brain-mcp endpoint
(the same MCP server Cici uses via Claude Code).

Required env vars:
    MCP_ENDPOINT   — https://<ref>.supabase.co/functions/v1/open-brain-mcp
    MCP_ACCESS_KEY — 64-char hex key securing the endpoint

Without these, the node returns a clear [C]-tagged warning and still sets
needs_more_research=False so the graph can compile and run in CI without secrets.

MCP wire format (JSON-RPC 2.0):
    POST {MCP_ENDPOINT}?key={MCP_ACCESS_KEY}
    {"jsonrpc":"2.0","method":"tools/call",
     "params":{"name":"search","arguments":{"q":"<query>","limit":<n>}},"id":1}

Response shape from open-brain-mcp:
    {"result":{"content":[{"type":"text","text":"..."}]}}
"""

import os
from functools import lru_cache

import httpx

from state import AgentState


_ENDPOINT = os.getenv("MCP_ENDPOINT", "")
_KEY = os.getenv("MCP_ACCESS_KEY", "")


@lru_cache(maxsize=1)
def _get_client() -> httpx.Client:
    """Shared httpx client — reuses the connection pool across node calls."""
    return httpx.Client(timeout=15.0)


def mcp_search(query: str, limit: int = 5) -> list[str]:
    """
    Call open-brain-mcp's `search` tool. Returns result strings tagged [C: supabase].

    Exported (no leading underscore) so parallel_search_graph.py and other
    modules can reuse the same search primitive without duplication.
    """
    if not _ENDPOINT or not _KEY:
        return [
            "[C: supabase/unavailable] MCP_ENDPOINT or MCP_ACCESS_KEY not set — "
            "set these env vars to enable live Supabase memory retrieval."
        ]

    payload = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "search",
            "arguments": {"q": query, "limit": limit},
        },
        "id": 1,
    }
    url = f"{_ENDPOINT.rstrip('/')}?key={_KEY}"

    response = _get_client().post(url, json=payload)
    response.raise_for_status()
    data = response.json()

    items = data.get("result", {}).get("content", [])
    results = [
        f"[C: supabase/search] {item['text']}"
        for item in items
        if item.get("type") == "text" and item.get("text")
    ]
    return results or ["[C: supabase/search] No memory results returned for this query."]


def supabase_memory_node(state: AgentState) -> dict:
    """
    Real memory retrieval — drop-in replacement for the mock researcher_node.

    Swap into an existing graph with one line change in graph.py:
        builder.add_node("researcher", supabase_memory_node)

    Reads:  state["current_topic"]  (set by analyzer_node)
    Writes: research_notes (appends live [C]-tagged Supabase results)
            needs_more_research = False
    """
    topic = state.get("current_topic", "")
    results = mcp_search(topic)

    return {
        "research_notes": list(state.get("research_notes", [])) + results,
        "needs_more_research": False,
    }
