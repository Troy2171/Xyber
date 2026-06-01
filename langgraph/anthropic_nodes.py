"""
anthropic_nodes.py — Claude-powered drop-in replacements for the OpenAI nodes.

Uses langchain-anthropic with claude-sonnet-4-6 (Cici's own model). The node
signatures match nodes.py exactly, so swapping providers requires only changing
which node functions are passed to builder.add_node().

Also exports build_claude_graph() — a variant of build_graph() that:
  • Uses Claude nodes instead of OpenAI nodes
  • Connects to Supabase via PostgresSaver for persistent cross-session checkpoints
    (falls back to MemorySaver if DATABASE_URL is not set)

Required env vars:
    ANTHROPIC_API_KEY — Claude API key
    DATABASE_URL      — Supabase PostgreSQL connection string (optional; enables persistence)
                        Format: postgresql://postgres:<password>@db.<ref>.supabase.co:5432/postgres

Usage:
    # Drop-in node swap
    from anthropic_nodes import claude_analyzer_node, claude_responder_node
    builder.add_node("analyzer", claude_analyzer_node)
    builder.add_node("responder", claude_responder_node)

    # Full graph with persistence
    from anthropic_nodes import build_claude_graph
    graph = build_claude_graph()
    result = graph.invoke({"messages": [HumanMessage(content="What is LangGraph?")]},
                          config={"configurable": {"thread_id": "my-session"}})
"""

import os
from functools import lru_cache

from langchain_core.messages import AIMessage

from state import AgentState


# ── LLM factory ───────────────────────────────────────────────────────────────

@lru_cache(maxsize=1)
def _get_claude() -> "ChatAnthropic":  # noqa: F821
    """Cached ChatAnthropic client. Raises ImportError if langchain-anthropic is missing."""
    try:
        from langchain_anthropic import ChatAnthropic
    except ImportError as exc:
        raise ImportError(
            "langchain-anthropic is required for anthropic_nodes.py.\n"
            "Install it with: pip install langchain-anthropic>=0.3.0"
        ) from exc

    return ChatAnthropic(model="claude-sonnet-4-6", temperature=0)


# ── Checkpointer factory ───────────────────────────────────────────────────────

def _get_checkpointer():
    """
    Return PostgresSaver if DATABASE_URL is set (persistent, production-grade),
    otherwise fall back to MemorySaver (in-process, good for local dev/tests).

    PostgresSaver connects to Supabase PostgreSQL and creates the checkpoint
    tables automatically on first use (.setup() call).
    """
    database_url = os.getenv("DATABASE_URL", "")

    if database_url:
        try:
            from langgraph.checkpoint.postgres import PostgresSaver
            saver = PostgresSaver.from_conn_string(database_url)
            saver.setup()   # idempotent: creates tables if they don't exist
            return saver
        except Exception as exc:
            print(
                f"[anthropic_nodes] PostgresSaver unavailable ({exc}); "
                "falling back to MemorySaver."
            )

    from langgraph.checkpoint.memory import MemorySaver
    return MemorySaver()


# ── Claude nodes ───────────────────────────────────────────────────────────────

def claude_analyzer_node(state: AgentState) -> dict:
    """
    Claude-powered analyzer. Extracts research topic from the latest message
    using structured prompting instead of keyword matching.

    Drop-in replacement for analyzer_node in nodes.py.
    """
    last_message = state["messages"][-1].content

    prompt = (
        "You are a research topic extractor. Given the user message below, identify "
        "the single most specific research topic it is asking about. Reply with ONLY "
        "the topic name — 2–5 words, no punctuation.\n\n"
        f"Message: {last_message}"
    )
    response = _get_claude().invoke(prompt)
    topic = response.content.strip()

    return {
        "current_topic": topic,
        "research_notes": [f"[C: in-session] Target topic identified: {topic}"],
        "needs_more_research": True,
    }


def claude_researcher_node(state: AgentState) -> dict:
    """
    Claude-powered researcher. Generates structured research notes for the topic.
    In production, replace the LLM generation here with supabase_memory_node
    to ground results in real Supabase memory.

    Drop-in replacement for researcher_node in nodes.py.
    """
    topic = state["current_topic"]
    existing = "\n".join(state.get("research_notes", []))

    prompt = (
        f"You are a concise research assistant. Generate 3 key facts about '{topic}'. "
        "Each fact must be a single sentence. Prefix each with 'Fact N: '.\n\n"
        f"Context already gathered:\n{existing}"
    )
    response = _get_claude().invoke(prompt)

    new_notes = [
        f"[C: in-session] {line.strip()}"
        for line in response.content.strip().splitlines()
        if line.strip()
    ]

    return {
        "research_notes": list(state.get("research_notes", [])) + new_notes,
        "needs_more_research": False,
    }


def claude_responder_node(state: AgentState) -> dict:
    """
    Claude-powered responder. Synthesizes the accumulated research notes into a
    concise, tier-annotated answer.

    Drop-in replacement for responder_node in nodes.py.
    Automatically references the tier system (A/B/C) in the prompt.
    """
    topic = state["current_topic"]
    notes = "\n".join(state.get("research_notes", []))

    prompt = (
        f"You are Cici, a concise AI research assistant. "
        f"Summarise the findings on '{topic}' using the notes below.\n\n"
        "Notes (tier tags: [A]=verified, [B]=structured doc, [C]=model synthesis/recall):\n"
        f"{notes}\n\n"
        "Keep your reply to 2–3 sentences. "
        "If notes are [C]-tier only, remind the user these are unverified."
    )
    response = _get_claude().invoke(prompt)

    return {"messages": [AIMessage(content=response.content)]}


# ── Full Claude graph ──────────────────────────────────────────────────────────

def build_claude_graph():
    """
    Build the research assistant graph with:
      • Claude nodes (claude-sonnet-4-6) instead of OpenAI
      • PostgresSaver (Supabase) if DATABASE_URL is set, else MemorySaver

    Returns a compiled, thread-safe CompiledGraph ready for .invoke() / .stream().
    """
    from langgraph.graph import StateGraph, START, END
    from routing import route_after_analysis

    builder = StateGraph(AgentState)

    builder.add_node("analyzer",   claude_analyzer_node)
    builder.add_node("researcher", claude_researcher_node)
    builder.add_node("responder",  claude_responder_node)

    builder.add_edge(START, "analyzer")
    builder.add_conditional_edges(
        "analyzer",
        route_after_analysis,
        {"researcher": "researcher", "responder": "responder"},
    )
    builder.add_edge("researcher", "responder")
    builder.add_edge("responder",  END)

    return builder.compile(checkpointer=_get_checkpointer())


# Module-level singleton — import `claude_graph` directly for quick use.
# Constructed lazily on first import; requires ANTHROPIC_API_KEY.
claude_graph = None  # set explicitly to avoid eager construction (API key check)


def get_claude_graph():
    """Return the module-level claude_graph singleton, building it on first call."""
    global claude_graph
    if claude_graph is None:
        claude_graph = build_claude_graph()
    return claude_graph
