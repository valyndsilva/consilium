"""Graph assembly: extract -> map_indications -> advocates -> review -> done.

review stays the phase 0 dummy: wiring the real auditor into the graph is
scoped to phase 5 (the full frontend rendering real auditor and mediator
output), not phase 4, whose PLAN.md bullets are indication mapping,
advocates and fan-out timing specifically.
"""

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from api.graph.nodes.advocates import advocates
from api.graph.nodes.done import done
from api.graph.nodes.extract import extract
from api.graph.nodes.map_indications import map_indications
from api.graph.nodes.review import review
from api.graph.state import ConsultState


def build_graph(checkpointer: AsyncPostgresSaver) -> CompiledStateGraph:
    builder = StateGraph(ConsultState)
    builder.add_node("extract", extract)
    builder.add_node("map_indications", map_indications)
    builder.add_node("advocates", advocates)
    builder.add_node("review", review)
    builder.add_node("done", done)
    builder.add_edge(START, "extract")
    builder.add_edge("extract", "map_indications")
    builder.add_edge("map_indications", "advocates")
    builder.add_edge("advocates", "review")
    builder.add_edge("review", "done")
    builder.add_edge("done", END)
    return builder.compile(checkpointer=checkpointer)
