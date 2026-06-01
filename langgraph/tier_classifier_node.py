"""
tier_classifier_node.py — Evidence tier annotation node for LangGraph.

Reads research_notes from state, classifies each note's source against Xyber's
three-tier evidence hierarchy (governed by source-priority/policy.json), and
produces annotated_notes with explicit [A], [B], or [C] tier tags.

Source → Tier mapping (policy.json rank order):
    Rank 1  users/cici/governed-state/  → [A]  Owner-approved canonical truth
    Rank 2  evidence/                   → [B]  Raw attributed captures
    Rank 3  prepared-context/           → [B]  Processed working syntheses
    Rank 4  supabase / MCP recall       → [C]  Runtime memory (unverified)
    Rank 5  in-session / untraced       → [C]  Conservative default

Notes already carrying a [A:…], [B:…], or [C:…] prefix (e.g. from
supabase_memory_node) are passed through unchanged to avoid double-tagging.

To use this node, your graph's state schema must include annotated_notes.
Use ExtendedAgentState (exported below) or add the field to your own TypedDict.
"""

import re
from typing import Annotated, List, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


_ALREADY_TAGGED = re.compile(r"^\[([ABC]):")

# (path substring, tier) — checked in order; first match wins.
_TIER_RULES: list[tuple[str, str]] = [
    ("users/cici/governed-state/", "A"),
    ("evidence/",                  "B"),
    ("prepared-context/",          "B"),
    ("supabase",                   "C"),
    ("[c:",                        "C"),   # already-tagged [C:…] notes (lower-cased match)
]


def _classify(note: str) -> str:
    """Return note with tier tag prepended; pass through if already tagged."""
    if _ALREADY_TAGGED.match(note):
        return note

    lower = note.lower()
    for trigger, tier in _TIER_RULES:
        if trigger in lower:
            return f"[{tier}: inferred-source] {note}"

    return f"[C: unclassified] {note}"


class ExtendedAgentState(TypedDict):
    """
    AgentState extended with annotated_notes. Use as the state schema for any
    graph that includes tier_classifier_node in its pipeline.

    Example graph build:
        builder = StateGraph(ExtendedAgentState)
        builder.add_node("tier_classifier", tier_classifier_node)
    """
    messages: Annotated[List[BaseMessage], add_messages]
    current_topic: str
    research_notes: List[str]
    needs_more_research: bool
    annotated_notes: List[str]


def tier_classifier_node(state: dict) -> dict:
    """
    Annotates research_notes with [A/B/C] tier tags based on source-path heuristics.

    Place between researcher and responder:
        analyzer → researcher → tier_classifier → responder → END

    Reads:  state["research_notes"]
    Writes: state["annotated_notes"]
    """
    notes = state.get("research_notes", [])
    return {"annotated_notes": [_classify(n) for n in notes]}
