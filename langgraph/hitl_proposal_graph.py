"""
hitl_proposal_graph.py — Human-in-the-loop proposal approval graph for Xyber.

Implements Xyber's governed-state proposal flow as a LangGraph graph:
    draft → human review (interrupt) → approved: write to queue / rejected: discard

Graph topology:
    START → draft_proposal → human_review [interrupt] → route_decision
                                                       ↓ approved
                                                  write_proposal → END
                                                       ↓ rejected
                                                  discard_proposal → END

Key LangGraph pattern:
    interrupt(value) — pauses graph execution and surfaces the draft to the caller.
    The graph resumes when the caller sends: graph.invoke(Command(resume=decision), config)

Proposal schema: proposals/schemas/proposal.schema.json
    Required: id, created_at, status, change_type, target_surface,
              summary, rationale, proposer

Usage:
    from hitl_proposal_graph import proposal_graph
    from langgraph.types import Command

    config = {"configurable": {"thread_id": "prop-session-001"}}

    # Step 1: draft and pause
    result = proposal_graph.invoke({
        "surface": "users/cici/governed-state/memory-policy/",
        "change_type": "update",
        "summary": "Extend retention window from 30 to 90 days.",
        "rationale": "BrewMind pilot requires longer context windows.",
        "proposer": "claude-code",
    }, config=config)
    # result["__interrupt__"] carries the draft for Xavier to review

    # Step 2: Xavier approves or rejects
    final = proposal_graph.invoke(Command(resume="approved"), config=config)
    print(final["proposal_id"])   # e.g. prop-20260601-001
"""

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, List, Optional, TypedDict

from langchain_core.messages import AIMessage, BaseMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import Command, interrupt


# ── Paths ─────────────────────────────────────────────────────────────────────

_REPO_ROOT = Path(__file__).resolve().parents[1]
_QUEUE_DIR = _REPO_ROOT / "proposals" / "queue"


# ── State schema ──────────────────────────────────────────────────────────────

class ProposalState(TypedDict, total=False):
    # Inputs (provided by caller at graph.invoke time)
    surface: str          # repo-relative path to the target governed-state surface
    change_type: str      # "add" | "update" | "remove" | "restructure" | "policy"
    summary: str          # ≤200 char one-sentence description
    rationale: str        # why this change should be made
    evidence_refs: List[str]
    proposer: str         # e.g. "claude-code", "xavier", "sync-agent"
    confidence: float     # 0.0–1.0

    # Built by draft_proposal_node
    proposal_draft: dict

    # Set by human_review_node after interrupt resumes
    decision: str         # "approved" | "rejected"

    # Set by write_proposal_node
    proposal_id: str
    proposal_path: str

    messages: Annotated[List[BaseMessage], add_messages]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _next_proposal_id() -> str:
    """Generate the next prop-YYYYMMDD-NNN id by scanning the queue directory."""
    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    prefix = f"prop-{today}-"

    existing = [
        f.name for f in _QUEUE_DIR.glob(f"prop-{today}-*.json")
    ] if _QUEUE_DIR.exists() else []

    nums = []
    for name in existing:
        m = re.search(r"prop-\d{8}-(\d+)", name)
        if m:
            nums.append(int(m.group(1)))

    next_num = (max(nums) + 1) if nums else 1
    return f"{prefix}{next_num:03d}"


# ── Nodes ─────────────────────────────────────────────────────────────────────

def draft_proposal_node(state: ProposalState) -> dict:
    """
    Build a complete proposal dict conforming to proposals/schemas/proposal.schema.json.
    Does not write any file — just assembles the draft for human review.
    """
    proposal_id = _next_proposal_id()
    draft = {
        "id": proposal_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "proposed",
        "change_type": state.get("change_type", "update"),
        "target_surface": state.get("surface", ""),
        "summary": state.get("summary", ""),
        "rationale": state.get("rationale", ""),
        "evidence_refs": state.get("evidence_refs", []),
        "proposed_diff_summary": state.get("summary", ""),
        "confidence": state.get("confidence", 0.7),
        "proposer": state.get("proposer", "claude-code"),
        "reviewer": None,
        "decided_at": None,
        "decision_notes": None,
    }
    return {
        "proposal_id": proposal_id,
        "proposal_draft": draft,
        "messages": [AIMessage(content=f"Proposal drafted: {proposal_id}")],
    }


def human_review_node(state: ProposalState) -> dict:
    """
    Pause execution and surface the draft proposal for Xavier's review.

    The graph halts here until the caller sends:
        graph.invoke(Command(resume="approved"), config=config)
        graph.invoke(Command(resume="rejected"), config=config)

    interrupt() returns the resume value ("approved" or "rejected").
    """
    draft = state.get("proposal_draft", {})
    decision = interrupt({
        "action": "review_proposal",
        "proposal_id": draft.get("id"),
        "draft": draft,
        "instructions": (
            'Resume with Command(resume="approved") to write the proposal to queue, '
            'or Command(resume="rejected") to discard it.'
        ),
    })
    return {"decision": decision}


def route_decision(state: ProposalState) -> str:
    """Route to write or discard based on Xavier's decision."""
    return "write_proposal" if state.get("decision") == "approved" else "discard_proposal"


def write_proposal_node(state: ProposalState) -> dict:
    """
    Write the approved proposal JSON to proposals/queue/.
    File name: prop-YYYYMMDD-NNN-<slug>.json
    """
    draft = state.get("proposal_draft", {})
    proposal_id = draft.get("id", "prop-unknown")

    # Build a filename-safe slug from the summary
    slug = re.sub(r"[^a-z0-9]+", "-", draft.get("summary", "change")[:40].lower()).strip("-")
    filename = f"{proposal_id}-{slug}.json"

    _QUEUE_DIR.mkdir(parents=True, exist_ok=True)
    proposal_path = str(_QUEUE_DIR / filename)

    with open(proposal_path, "w") as f:
        json.dump(draft, f, indent=2)

    msg = f"Proposal written: {proposal_path}"
    return {
        "proposal_path": proposal_path,
        "messages": [AIMessage(content=msg)],
    }


def discard_proposal_node(state: ProposalState) -> dict:
    """Log the rejection and exit cleanly without writing any files."""
    proposal_id = state.get("proposal_id", "unknown")
    msg = f"Proposal {proposal_id} rejected — no file written."
    return {"messages": [AIMessage(content=msg)]}


# ── Graph ─────────────────────────────────────────────────────────────────────

def build_proposal_graph():
    builder = StateGraph(ProposalState)

    builder.add_node("draft_proposal",   draft_proposal_node)
    builder.add_node("human_review",     human_review_node)
    builder.add_node("write_proposal",   write_proposal_node)
    builder.add_node("discard_proposal", discard_proposal_node)

    builder.add_edge(START, "draft_proposal")
    builder.add_edge("draft_proposal", "human_review")
    builder.add_conditional_edges(
        "human_review",
        route_decision,
        {"write_proposal": "write_proposal", "discard_proposal": "discard_proposal"},
    )
    builder.add_edge("write_proposal",   END)
    builder.add_edge("discard_proposal", END)

    return builder.compile(checkpointer=MemorySaver())


proposal_graph = build_proposal_graph()


# ── CLI convenience ───────────────────────────────────────────────────────────

if __name__ == "__main__":
    config = {"configurable": {"thread_id": "hitl-demo-001"}}

    print("Step 1: Drafting proposal…")
    result = proposal_graph.invoke(
        {
            "surface": "users/cici/governed-state/memory-policy/",
            "change_type": "update",
            "summary": "Extend memory retention window from 30 to 90 days.",
            "rationale": "BrewMind pilot requires longer context windows for member tracking.",
            "proposer": "claude-code",
            "confidence": 0.8,
        },
        config=config,
    )

    interrupts = result.get("__interrupt__", [])
    if interrupts:
        draft = interrupts[0].value
        print("\nProposal ready for review:")
        print(json.dumps(draft.get("draft", {}), indent=2))
        decision = input("\nApprove? [approved/rejected]: ").strip() or "approved"
    else:
        decision = "approved"

    print(f"\nStep 2: Resuming with decision='{decision}'…")
    final = proposal_graph.invoke(Command(resume=decision), config=config)

    msgs = final.get("messages", [])
    if msgs:
        print(msgs[-1].content)
