"""Graph assembly:

extract -> map_indications -> advocates -> review -> mediate
  -> [escalated: report] or [awaiting_signoff: signoff]
signoff -> report -> done

An escalated mediation (coverage floor still failing after two passes)
skips the sign-off interrupt entirely: there is nothing to sign off on. A
clinician's sign-off decision is terminal either way, approved or rejected;
see signoff.py. report no-ops for an escalated run either way, so every path
converges there before done.
"""

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from api.graph.nodes.advocates import advocates
from api.graph.nodes.done import done
from api.graph.nodes.extract import extract
from api.graph.nodes.map_indications import map_indications
from api.graph.nodes.mediate import mediate
from api.graph.nodes.report import report
from api.graph.nodes.review import review
from api.graph.nodes.signoff import signoff
from api.graph.state import ConsultState


def _route_after_mediate(state: ConsultState) -> str:
    return "report" if state.status == "escalated" else "signoff"


def build_graph(checkpointer: AsyncPostgresSaver) -> CompiledStateGraph:
    builder = StateGraph(ConsultState)
    builder.add_node("extract", extract)
    builder.add_node("map_indications", map_indications)
    builder.add_node("advocates", advocates)
    builder.add_node("review", review)
    builder.add_node("mediate", mediate)
    builder.add_node("signoff", signoff)
    builder.add_node("report", report)
    builder.add_node("done", done)
    builder.add_edge(START, "extract")
    builder.add_edge("extract", "map_indications")
    builder.add_edge("map_indications", "advocates")
    builder.add_edge("advocates", "review")
    builder.add_edge("review", "mediate")
    builder.add_conditional_edges("mediate", _route_after_mediate, ["report", "signoff"])
    builder.add_edge("signoff", "report")
    builder.add_edge("report", "done")
    builder.add_edge("done", END)
    return builder.compile(checkpointer=checkpointer)
