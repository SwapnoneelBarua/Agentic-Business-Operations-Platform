"""LangGraph workflow construction."""

from __future__ import annotations

from functools import partial

from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from app.agents.edges.routing import after_plan, after_tools, after_verify
from app.agents.nodes.approval_proposal import propose_approval_node
from app.agents.nodes.planner import classify_node, plan_node
from app.agents.nodes.response_generator import generate_response_node
from app.agents.nodes.tool_executor import execute_tools_node
from app.agents.nodes.tool_selector import tool_selection_node
from app.agents.nodes.verifier import verify_results_node
from app.agents.state import AgentState
from app.core.config import settings
from app.integrations.llm.providers import LLMClient
from app.tools.registry import ToolRegistry


def build_graph(db: Session, *, llm: LLMClient | None = None):
    """Build the controlled LangGraph workflow."""
    registry = ToolRegistry(db)

    graph = StateGraph(AgentState)
    graph.add_node("classify", partial(classify_node, llm=llm))
    graph.add_node("plan", partial(plan_node, max_email_drafts=settings.max_email_drafts))
    graph.add_node("select_tools", partial(tool_selection_node, registry=registry))
    graph.add_node("execute_tools", partial(execute_tools_node, registry=registry))
    graph.add_node("propose_approval", partial(propose_approval_node, registry=registry))
    graph.add_node("verify", verify_results_node)
    graph.add_node("respond", partial(generate_response_node, llm=llm))

    graph.add_edge(START, "classify")
    graph.add_edge("classify", "plan")
    graph.add_conditional_edges("plan", after_plan, {"tools": "select_tools", "end": "respond"})
    graph.add_edge("select_tools", "execute_tools")
    graph.add_conditional_edges(
        "execute_tools",
        after_tools,
        {"approval": "propose_approval", "verify": "verify"},
    )
    graph.add_edge("propose_approval", "verify")
    graph.add_conditional_edges(
        "verify", after_verify, {"respond": "respond"}
    )
    graph.add_edge("respond", END)
    return graph.compile()
