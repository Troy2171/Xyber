"""
routing.py — Conditional routing logic for the research assistant graph.

LangGraph calls this function after the `analyzer` node completes. It receives
the *current* state snapshot and must return a string that matches one of the
edge target keys registered in add_conditional_edges().
"""

from state import AgentState


def route_after_analysis(state: AgentState) -> str:
    """
    Decide the next node after the analyzer has run.

    - If needs_more_research is True (or missing), send to `researcher`.
    - If the topic is already fully understood (needs_more_research=False),
      skip research and go directly to `responder`.

    This models the conditional branch in the state machine:

        analyzer ──(needs_more_research=True)──► researcher ──► responder
                 ──(needs_more_research=False)──► responder
    """
    if state.get("needs_more_research", True):
        return "researcher"
    return "responder"
