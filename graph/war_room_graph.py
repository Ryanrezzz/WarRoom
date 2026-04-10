"""LangGraph War Room — Sequential agent graph wiring."""

import logging
from typing import TypedDict, Any

from langgraph.graph import StateGraph, START, END

from agents.pm_agent import pm_agent
from agents.data_analyst_agent import data_analyst_agent
from agents.marketing_agent import marketing_agent
from agents.risk_agent import risk_agent
from agents.orchestrator import orchestrator

logger = logging.getLogger(__name__)


class WarRoomState(TypedDict):
    metrics_data: Any
    feedback_data: Any
    release_notes: str
    pm_analysis: dict
    data_analysis: dict
    marketing_analysis: dict
    risk_analysis: dict
    final_decision: dict


def _make_logged_node(name, func, next_name):
    """Wrap an agent function with edge transition logging."""
    def wrapper(state):
        logger.info(f"Graph Edge: {name} → (executing)")
        result = func(state)
        logger.info(f"Graph Edge: {name} → {next_name}")
        return result
    return wrapper


# Build the graph
def build_war_room_graph():
    """Construct and compile the War Room LangGraph."""
    graph = StateGraph(WarRoomState)

    # Add nodes with transition logging wrappers
    graph.add_node("pm_agent", _make_logged_node("pm_agent", pm_agent, "data_analyst_agent"))
    graph.add_node("data_analyst_agent", _make_logged_node("data_analyst_agent", data_analyst_agent, "marketing_agent"))
    graph.add_node("marketing_agent", _make_logged_node("marketing_agent", marketing_agent, "risk_agent"))
    graph.add_node("risk_agent", _make_logged_node("risk_agent", risk_agent, "orchestrator"))
    graph.add_node("orchestrator", _make_logged_node("orchestrator", orchestrator, "END"))

    # Wire edges: START → PM → Data Analyst → Marketing → Risk → Orchestrator → END
    logger.info("Graph Edge: START → pm_agent")
    graph.add_edge(START, "pm_agent")
    graph.add_edge("pm_agent", "data_analyst_agent")
    graph.add_edge("data_analyst_agent", "marketing_agent")
    graph.add_edge("marketing_agent", "risk_agent")
    graph.add_edge("risk_agent", "orchestrator")
    graph.add_edge("orchestrator", END)

    compiled = graph.compile()
    logger.info("War Room graph compiled successfully.")
    return compiled


# Expose the compiled graph
war_room_graph = build_war_room_graph()
