"""Graph assembly: extract -> review -> done, wired to the checkpointer."""

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from api.graph.nodes.done import done
from api.graph.nodes.extract import extract
from api.graph.nodes.review import review
from api.graph.state import ConsultState


def build_graph(checkpointer: AsyncPostgresSaver) -> CompiledStateGraph:
    builder = StateGraph(ConsultState)
    builder.add_node("extract", extract)
    builder.add_node("review", review)
    builder.add_node("done", done)
    builder.add_edge(START, "extract")
    builder.add_edge("extract", "review")
    builder.add_edge("review", "done")
    builder.add_edge("done", END)
    return builder.compile(checkpointer=checkpointer)
