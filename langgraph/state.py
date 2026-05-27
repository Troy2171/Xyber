"""
state.py — AgentState schema for the LangGraph research assistant.

The key insight: use Annotated + add_messages so LangGraph *appends* new
messages to the history rather than overwriting the list on each turn.
All other fields are plain TypedDict values that nodes update via partial dicts.
"""

from typing import Annotated, TypedDict, List

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    # add_messages is a reducer: new messages are APPENDED, not replaced.
    # This means every .stream() or .invoke() call for the same thread_id
    # accumulates the full conversation automatically — no manual history mgmt.
    messages: Annotated[List[BaseMessage], add_messages]

    # Custom state fields tracked across the pipeline:
    current_topic: str          # extracted by analyzer_node
    research_notes: List[str]   # accumulated by researcher_node
    needs_more_research: bool   # flag that drives conditional routing
