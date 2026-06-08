"""
LangGraph StateGraph for the rate-extraction agent.

Topology:
  START
    → chat_node          (routes: s3_keys present → ingest_node,
                                  docs present + no plan + HumanMessage → plan_generation_node,
                                  else LLM reply → END)
    → ingest_node        (parks at END — waits for user extraction intent on next turn)
    → plan_generation_node  (Command routing: clarification pending → plan_clarification_hitl_node,
                              plan ready → plan_confirmation_hitl_node, error → start_over_node)
    → plan_clarification_hitl_node  (Command: → plan_generation_node)
    → plan_confirmation_hitl_node  (loops back to plan_generation_node or
                                    routes to start_over_node after 10 cycles)
    → plan_reuse_hitl_node  (confirmed → extraction_node, cancelled → chat_node)
    → extraction_node
    → approval_hitl_node  (approved → export_node,
                           rejected → plan_generation_node with feedback,
                           cap exceeded → start_over_node)
    → export_node
    → END

  start_over_node edges to END.

Graph is compiled lazily via compile_graph(checkpointer) called from main.py lifespan
so the AsyncPostgresSaver connection pool is ready before the graph is built.
"""

from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy

from src.agent.nodes.chat import chat_node
from src.agent.nodes.export import (
    approval_hitl_node,
    export_node,
)
from src.agent.nodes.extract import extraction_node
from src.agent.nodes.ingest import ingest_node
from src.agent.nodes.plan import (
    plan_clarification_hitl_node,
    plan_confirmation_hitl_node,
    plan_generation_node,
    plan_reuse_hitl_node,
    start_over_node,
)
from src.agent.state import AgentState

_s3_retry = RetryPolicy(max_attempts=3)

builder = StateGraph(AgentState)

# Register nodes
builder.add_node("chat_node", chat_node)
builder.add_node("ingest_node", ingest_node, retry_policy=_s3_retry)
builder.add_node("plan_generation_node", plan_generation_node)
builder.add_node("plan_clarification_hitl_node", plan_clarification_hitl_node)
builder.add_node("plan_confirmation_hitl_node", plan_confirmation_hitl_node)
builder.add_node("extraction_node", extraction_node)
builder.add_node("approval_hitl_node", approval_hitl_node)
builder.add_node("export_node", export_node, retry_policy=_s3_retry)
builder.add_node("start_over_node", start_over_node)
builder.add_node("plan_reuse_hitl_node", plan_reuse_hitl_node)

# Static edges
builder.add_edge(START, "chat_node")
builder.add_edge("ingest_node", END)
# chat_node routes via Command
# plan_generation_node routes via Command
# plan_clarification_hitl_node routes via Command
# plan_confirmation_hitl_node routes via Command
builder.add_edge("extraction_node", "approval_hitl_node")
# approval_hitl_node routes via Command: export_node | plan_generation_node | start_over_node
builder.add_edge("export_node", END)
builder.add_edge("start_over_node", END)


def compile_graph(checkpointer):
    """Compile the graph with the given checkpointer. Called once during app lifespan."""
    return builder.compile(checkpointer=checkpointer)


# Convenience export used by tests and tooling that don't need persistence.
graph = builder.compile()
