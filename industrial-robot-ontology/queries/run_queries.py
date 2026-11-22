"""Run the six example SPARQL competency queries with RDFLib."""

from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

from rdflib import Graph, Namespace, RDF

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    # Support both `python queries/run_queries.py` and package/module imports.
    sys.path.insert(0, str(ROOT))

from reasoning.rdf_io import load_qualitative_networks


IRO = Namespace("https://example.org/industrial-robot-ontology#")
QUERY_FILES = {
    "Q1": "q1_available_tools.rq",
    "Q2": "q2_robot_location.rq",
    "Q3": "q3_events_before_move.rq",
    "Q4": "q4_ordered_itinerary_places.rq",
    "Q5": "q5_machines_with_function.rq",
    "Q6": "q6_robots_colocated.rq",
}


def load_example() -> Graph:
    """Load the explicit example RDF graph."""
    return Graph().parse(ROOT / "data" / "example.ttl", format="turtle")


def run_query(graph: Graph, question: str) -> list[dict[str, Any]]:
    """Execute one named query and return each row as a variable mapping."""
    try:
        filename = QUERY_FILES[question.upper()]
    except KeyError as exc:
        raise ValueError(f"Unknown competency question {question!r}; choose Q1-Q6") from exc
    source = (ROOT / "queries" / filename).read_text(encoding="utf-8")
    result = graph.query(source)
    return [dict(row.asdict()) for row in result]


def run_q3_with_reasoning(graph: Graph) -> list[dict[str, Any]]:
    """Answer Q3 using SPARQL and definite Allen network conclusions.

    The SPARQL query handles point-timed events and interval events whose
    ``before`` relation is explicitly asserted. This wrapper additionally
    includes interval events for which path consistency establishes the
    singleton Allen relation ``before``. It never mutates the RDF graph and
    does not return merely possible-before candidates.
    """
    events = {row["event"] for row in run_query(graph, "Q3")}
    networks = load_qualitative_networks(graph)
    if not networks.temporal.path_consistency():
        raise ValueError("Cannot answer Q3: the Allen interval network is inconsistent")

    # Q3's .rq file intentionally asks the concrete example question. For that
    # query, keep the same robot and destination bindings while consulting the
    # qualitative network for interval-only or indirectly related events.
    robot, destination = IRO.robotA, IRO.packagingCell
    for move in graph.subjects(RDF.type, IRO.MoveEvent):
        if move != IRO.moveEventA:
            continue
        if robot not in graph.objects(move, IRO.hasActor):
            continue
        if destination not in graph.objects(move, IRO.toPlace):
            continue
        move_intervals = list(graph.objects(move, IRO.duringInterval))
        if len(move_intervals) != 1:
            continue
        move_interval = move_intervals[0]
        for event, event_interval in graph.subject_objects(IRO.duringInterval):
            if robot not in graph.objects(event, IRO.hasActor) and robot not in graph.objects(event, IRO.hasParticipant):
                continue
            if networks.temporal.candidates(event_interval, move_interval) == frozenset({"before"}):
                events.add(event)
    return [{"event": event} for event in sorted(events, key=str)]


if __name__ == "__main__":
    graph = load_example()
    for name in QUERY_FILES:
        rows = run_q3_with_reasoning(graph) if name == "Q3" else run_query(graph, name)
        print(f"{name}: {rows}")
