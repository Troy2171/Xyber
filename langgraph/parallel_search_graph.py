"""
parallel_search_graph.py — Fan-out deep search graph for Xyber.

Implements the deep-searcher agent's 5-step protocol as a proper LangGraph graph
with concurrent sub-question execution using the Send() API.

Graph topology:
    START → decompose → [Send fan-out → N × sub_search] → synthesize → END

Key LangGraph patterns:
    Send()        — dynamically spawns one sub_search_node per sub-question in parallel
    operator.add  — reducer that fan-ins sub_results from all parallel branches

Usage:
    from parallel_search_graph import deep_search_graph
    result = deep_search_graph.invoke({"query": "What is Cici's memory policy?"})
    print(result["synthesis"])

Env vars (optional — node degrades gracefully without them):
    MCP_ENDPOINT, MCP_ACCESS_KEY   — enables live Supabase memory search
    ANTHROPIC_API_KEY              — enables Claude-powered decompose + synthesize nodes
                                     (falls back to keyword splitting if absent)
"""

import operator
import os
from functools import lru_cache
from typing import Annotated, List, TypedDict

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Send

from supabase_memory_node import mcp_search


# ── State schema ──────────────────────────────────────────────────────────────

class DeepSearchState(TypedDict, total=False):
    query: str                                          # required: initial search query
    sub_questions: List[str]                            # decomposed sub-questions
    current_sub_question: str                           # per-branch: set by Send()
    sub_results: Annotated[List[str], operator.add]    # fan-in accumulator
    synthesis: str                                      # final tier-annotated answer
    messages: Annotated[List[BaseMessage], add_messages]


# ── LLM (lazy, optional) ──────────────────────────────────────────────────────

@lru_cache(maxsize=1)
def _get_llm():
    """Return Claude if ANTHROPIC_API_KEY is set, else a simple keyword splitter."""
    try:
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(model="claude-sonnet-4-6", temperature=0)
    except (ImportError, Exception):
        return None


# ── Nodes ─────────────────────────────────────────────────────────────────────

def decompose_node(state: DeepSearchState) -> dict:
    """
    Break the query into 3–5 orthogonal sub-questions.
    Uses Claude when available; falls back to a simple rule-based split.
    """
    query = state.get("query", "")
    llm = _get_llm()

    if llm is not None:
        prompt = (
            "You are a research assistant. Break the following query into exactly 4 "
            "orthogonal sub-questions that together fully cover it. Each sub-question "
            "must approach the topic from a distinct angle: What / Why / How / What-not.\n\n"
            f"Query: {query}\n\n"
            "Return ONLY a numbered list of sub-questions, one per line. No preamble."
        )
        response = llm.invoke(prompt)
        lines = [
            ln.lstrip("0123456789.). ").strip()
            for ln in response.content.strip().splitlines()
            if ln.strip()
        ]
        sub_questions = [ln for ln in lines if ln][:5]
    else:
        # Fallback: build sub-questions mechanically from the query
        sub_questions = [
            f"What is the current state of: {query}?",
            f"Why does this matter or what is the rationale behind: {query}?",
            f"How is this implemented or actioned: {query}?",
            f"What has been rejected or is unknown about: {query}?",
        ]

    return {"sub_questions": sub_questions}


def sub_search_node(state: DeepSearchState) -> dict:
    """
    Search Supabase memory for one sub-question. Each branch runs concurrently.
    Results are accumulated into sub_results via the operator.add reducer.
    """
    q = state.get("current_sub_question", "")
    results = mcp_search(q, limit=3)
    summary = f"Sub-question: {q}\n" + "\n".join(f"  • {r}" for r in results)
    return {"sub_results": [summary]}


def synthesize_node(state: DeepSearchState) -> dict:
    """
    Produce a tier-annotated synthesis from all collected sub_results.
    Matches the output format specified in .claude/agents/deep-searcher.md.
    """
    query = state.get("query", "")
    sub_results = state.get("sub_results", [])
    combined = "\n\n".join(sub_results)
    llm = _get_llm()

    if llm is not None:
        prompt = (
            "You are Cici's deep-search synthesizer. Using the sub-question results below, "
            "produce a structured synthesis. Tag every claim [A], [B], or [C] based on its "
            "source:\n"
            "  [A] = users/cici/governed-state/ (owner-approved)\n"
            "  [B] = evidence/ or prepared-context/ (structured doc)\n"
            "  [C] = Supabase MCP recall or unverified (mark as investigation input only)\n\n"
            f"Original query: {query}\n\n"
            f"Sub-question results:\n{combined}\n\n"
            "Output format:\n"
            "## Direct answer\n<2-4 sentences>\n\n"
            "## Key findings\n- <finding> [tier]\n\n"
            "## Gaps\n- <unanswered sub-question>\n\n"
            "## Recommended actions\n- <action> (capture/verify/propose)"
        )
        response = llm.invoke(prompt)
        synthesis = response.content
    else:
        synthesis = (
            f"## Deep Search Results\nQuery: {query}\n\n"
            f"## Sub-question findings\n{combined}\n\n"
            "(Install langchain-anthropic and set ANTHROPIC_API_KEY for LLM synthesis.)"
        )

    return {
        "synthesis": synthesis,
        "messages": [AIMessage(content=synthesis)],
    }


# ── Routing ───────────────────────────────────────────────────────────────────

def route_to_sub_searches(state: DeepSearchState) -> list[Send]:
    """Fan-out: one sub_search_node invocation per sub-question, all concurrent."""
    return [
        Send("sub_search", {**state, "current_sub_question": q})
        for q in state.get("sub_questions", [])
    ]


# ── Graph ─────────────────────────────────────────────────────────────────────

def build_deep_search_graph():
    builder = StateGraph(DeepSearchState)

    builder.add_node("decompose",  decompose_node)
    builder.add_node("sub_search", sub_search_node)
    builder.add_node("synthesize", synthesize_node)

    builder.add_edge(START, "decompose")
    builder.add_conditional_edges("decompose", route_to_sub_searches, ["sub_search"])
    builder.add_edge("sub_search", "synthesize")
    builder.add_edge("synthesize", END)

    return builder.compile(checkpointer=MemorySaver())


deep_search_graph = build_deep_search_graph()


# ── CLI convenience ───────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys

    query = " ".join(sys.argv[1:]) or "What is Cici's memory retention policy?"
    config = {"configurable": {"thread_id": "deep-search-demo"}}

    print(f"\nQuery: {query}\n{'─' * 60}")
    result = deep_search_graph.invoke({"query": query}, config=config)
    print(result.get("synthesis", "(no synthesis produced)"))
