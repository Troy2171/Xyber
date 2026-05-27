"""
demo.py — Runnable demonstration of the research assistant.

What this shows
───────────────
1. Multi-turn memory within one thread_id
   Turn 1 sets current_topic = "AI State Management".
   Turn 2 asks a follow-up — the agent still knows the topic because the
   checkpointer rehydrates all state from the previous turn automatically.

2. Thread isolation across thread_ids
   session_xyz_456 starts completely fresh — it has no knowledge of what
   session_abc_123 discussed.

Setup
─────
    pip install -r requirements.txt
    export OPENAI_API_KEY=sk-...   # or add to a .env file

Then run:
    python demo.py
"""

import os
import sys
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage

# Load .env if present (OPENAI_API_KEY)
load_dotenv()

if not os.getenv("OPENAI_API_KEY"):
    print(
        "⚠️  OPENAI_API_KEY is not set.\n"
        "   Set it in your shell or create a .env file with:\n"
        "       OPENAI_API_KEY=sk-...\n"
        "   Aborting demo.",
        file=sys.stderr,
    )
    sys.exit(1)

from graph import graph  # noqa: E402 — import after env check


# ─────────────────────────────────────────────────────────────────────────────
# Helper
# ─────────────────────────────────────────────────────────────────────────────

def run_turn(label: str, user_text: str, config: dict) -> None:
    """Stream one turn and pretty-print each node's partial state update."""
    print(f"\n{'═' * 60}")
    print(f"  {label}")
    print(f"  User: \"{user_text}\"")
    print(f"{'═' * 60}")

    events = graph.stream(
        {"messages": [HumanMessage(content=user_text)]},
        config=config,
        stream_mode="updates",   # emit one dict per node containing its partial update
    )

    for event in events:
        for node_name, update in event.items():
            print(f"\n  [{node_name}]")
            for key, value in update.items():
                if key == "messages":
                    for msg in value:
                        print(f"    messages → {msg.__class__.__name__}: {msg.content[:120]}")
                else:
                    print(f"    {key} → {value}")

    print()


# ─────────────────────────────────────────────────────────────────────────────
# Session A — two turns, same thread_id → memory is preserved
# ─────────────────────────────────────────────────────────────────────────────
config_a = {"configurable": {"thread_id": "session_abc_123"}}

run_turn(
    "Session A — Turn 1",
    "Explain LangGraph state management to me.",
    config_a,
)

run_turn(
    "Session A — Turn 2  (follow-up; agent still knows the topic)",
    "Can you elaborate on Fact 1?",
    config_a,
)

# ─────────────────────────────────────────────────────────────────────────────
# Session B — brand-new thread_id → completely isolated state
# ─────────────────────────────────────────────────────────────────────────────
config_b = {"configurable": {"thread_id": "session_xyz_456"}}

run_turn(
    "Session B — Turn 1  (independent user; no shared state with Session A)",
    "Tell me about LangGraph checkpointing.",
    config_b,
)

# ─────────────────────────────────────────────────────────────────────────────
# Inspect the raw checkpointed state for Session A
# ─────────────────────────────────────────────────────────────────────────────
print("─" * 60)
print("  Checkpointed state snapshot for session_abc_123")
print("─" * 60)

snapshot = graph.get_state(config_a)
print(f"  current_topic    : {snapshot.values.get('current_topic')}")
print(f"  needs_more_research: {snapshot.values.get('needs_more_research')}")
print(f"  research_notes   :")
for note in snapshot.values.get("research_notes", []):
    print(f"    • {note}")
print(f"  messages in history: {len(snapshot.values.get('messages', []))}")
