"""
graph.py — Builds and compiles the LangGraph research assistant.

Graph topology
──────────────
    START
      │
      ▼
  [analyzer]  ── needs_more_research=True  ──► [researcher] ──► [responder] ──► END
               ── needs_more_research=False ──────────────────► [responder] ──► END

Checkpointing
─────────────
MemorySaver   → in-process dict, great for tests and notebooks.
SqliteSaver   → file-based, survives process restarts.
PostgresSaver → production-grade, multi-process safe.

To swap the checkpointer, replace the two lines marked # ← SWAP HERE with:

    from langgraph.checkpoint.sqlite import SqliteSaver
    memory = SqliteSaver.from_conn_string("checkpoints.db")    # ← SWAP HERE

or for Postgres:

    from langgraph.checkpoint.postgres import PostgresSaver
    memory = PostgresSaver.from_conn_string(os.environ["DATABASE_URL"])  # ← SWAP HERE

No other code changes are needed — the graph, nodes, and state are all
checkpointer-agnostic.
"""

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from state import AgentState
from nodes import analyzer_node, researcher_node, responder_node
from routing import route_after_analysis


def build_graph() -> "CompiledGraph":  # noqa: F821 — type hint only
    """
    Construct, wire, and compile the research assistant graph.

    Returns the compiled graph, ready to call .stream() or .invoke() on.
    """
    # ── 1. Initialise the builder with our custom state schema ──────────────
    builder = StateGraph(AgentState)

    # ── 2. Register nodes ───────────────────────────────────────────────────
    builder.add_node("analyzer", analyzer_node)
    builder.add_node("researcher", researcher_node)
    builder.add_node("responder", responder_node)

    # ── 3. Wire the edges ───────────────────────────────────────────────────
    # Entry point
    builder.add_edge(START, "analyzer")

    # Conditional branch from analyzer → researcher OR responder
    builder.add_conditional_edges(
        "analyzer",
        route_after_analysis,          # routing function
        {
            "researcher": "researcher",
            "responder": "responder",
        },
    )

    # Linear tail: research always flows into the responder, then stops
    builder.add_edge("researcher", "responder")
    builder.add_edge("responder", END)

    # ── 4. Attach a checkpointer ─────────────────────────────────────────────
    # ← SWAP HERE for SqliteSaver / PostgresSaver in production
    memory = MemorySaver()

    # compile() returns a CompiledGraph that is thread-safe and reentrant.
    return builder.compile(checkpointer=memory)


# Module-level singleton — import `graph` directly in demo.py or tests.
graph = build_graph()
