"""
nodes.py — The three processing nodes of the research assistant.

Each node is a plain Python function:
    (state: AgentState) -> dict   # partial state update

LangGraph merges the returned dict back into the global state before
saving a checkpoint and routing to the next node. Nodes never mutate
state in-place — they return what changed, nothing more.
"""

import os
from functools import lru_cache

from langchain_core.messages import AIMessage
from langchain_openai import ChatOpenAI

from state import AgentState

# ---------------------------------------------------------------------------
# LLM client — lazily instantiated on first call so importing this module
# does NOT require OPENAI_API_KEY to be set at import time.  This lets the
# smoke test (`python -c "from graph import graph"`) succeed without a key.
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def _get_llm() -> ChatOpenAI:
    """Return a cached ChatOpenAI client. Constructed on first use."""
    return ChatOpenAI(model="gpt-4o", temperature=0)


# ---------------------------------------------------------------------------
# Node 1: Analyzer
# ---------------------------------------------------------------------------
def analyzer_node(state: AgentState) -> dict:
    """
    Analyzes the latest user message to extract the research topic and
    seeds the research_notes list with an initial observation.

    Returns partial state: current_topic, research_notes, needs_more_research.

    In a production system you'd use LLM structured output (e.g. .with_structured_output)
    to extract a richer intent object. Here we use keyword matching to keep the
    example dependency-light and runnable without credits.
    """
    last_message = state["messages"][-1].content

    # Simple keyword-based topic extraction (replace with structured LLM call)
    if "state" in last_message.lower() or "langgraph" in last_message.lower():
        topic = "AI State Management"
    elif "checkpoint" in last_message.lower() or "memory" in last_message.lower():
        topic = "LangGraph Checkpointing"
    else:
        topic = "General AI"

    return {
        "current_topic": topic,
        "research_notes": [f"Target topic identified: {topic}"],
        "needs_more_research": True,   # always trigger research on first analysis
    }


# ---------------------------------------------------------------------------
# Node 2: Researcher
# ---------------------------------------------------------------------------
def researcher_node(state: AgentState) -> dict:
    """
    Simulates a RAG / tool lookup step that gathers supporting facts for
    the current topic, then appends them to research_notes.

    Sets needs_more_research=False to signal the conditional router that
    the responder can now generate the final answer.

    In production: replace the static `notes` dict with a real retrieval
    call (e.g. a Tavily search tool, a vector DB query, or an API fetch).
    """
    topic = state["current_topic"]

    # Topic-specific mock facts (simulating a knowledge base or search result)
    notes_by_topic: dict[str, list[str]] = {
        "AI State Management": [
            "Fact 1: LangGraph relies on checkpointers for time travel — "
            "you can replay any past state snapshot.",
            "Fact 2: State is decoupled from the execution graph; nodes only "
            "see and return the fields they care about.",
        ],
        "LangGraph Checkpointing": [
            "Fact 1: MemorySaver is an in-process dict — perfect for tests "
            "and single-process apps.",
            "Fact 2: SqliteSaver and PostgresSaver are drop-in replacements "
            "that survive process restarts.",
        ],
        "General AI": [
            "Fact 1: Large language models predict the next token given a context window.",
            "Fact 2: Retrieval-augmented generation grounds LLM answers in "
            "up-to-date external documents.",
        ],
    }

    new_notes = notes_by_topic.get(
        topic,
        [f"Fact 1: No specialised notes found for topic '{topic}'."],
    )

    return {
        # Accumulate — do not overwrite existing notes from the analyzer
        "research_notes": state["research_notes"] + new_notes,
        "needs_more_research": False,
    }


# ---------------------------------------------------------------------------
# Node 3: Responder
# ---------------------------------------------------------------------------
def responder_node(state: AgentState) -> dict:
    """
    Formulates the final answer by prompting the LLM with the accumulated
    research notes and appending the AI reply to the message history.

    Returning {"messages": [AIMessage(...)]} triggers the add_messages reducer,
    which *appends* the reply to the existing conversation — it does NOT
    overwrite earlier HumanMessages or AIMessages.
    """
    topic = state["current_topic"]
    notes = "\n".join(state["research_notes"])

    prompt = (
        f"You are a concise technical assistant. "
        f"Summarise the findings on '{topic}' using these notes:\n{notes}\n\n"
        f"Keep your reply to 2–3 sentences."
    )

    response = _get_llm().invoke(prompt)

    # Only the messages field is updated; all other state fields are untouched
    return {"messages": [AIMessage(content=response.content)]}
