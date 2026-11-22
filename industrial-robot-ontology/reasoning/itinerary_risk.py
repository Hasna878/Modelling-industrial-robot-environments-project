"""Itinerary overlap and qualitative collision-risk assessment.

This module reports co-occurring qualitative route regions and time intervals.
It does not predict or assert a physical collision.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pyshacl import validate as validate_shacl
from rdflib import Graph, Literal, RDF, RDFS, URIRef
from rdflib.namespace import SH, XSD

from .allen import classify_intervals
from .network import QualitativeNetwork
from .rdf_io import load_qualitative_networks
from .rcc8 import RCC8, RCC8_RELATIONS


NS = "https://example.org/industrial-robot-ontology#"
OWL_TIME = "http://www.w3.org/2006/time#"
TIME_STAMP = URIRef(OWL_TIME + "inXSDDateTimeStamp")


def iri(local: str) -> URIRef:
    return URIRef(NS + local)


class V:
    Itinerary = iri("Itinerary")
    ItineraryStep = iri("ItineraryStep")
    Robot = iri("Robot")
    MoveEvent = iri("MoveEvent")
    Interval = iri("Interval")
    SpatialRegion = iri("SpatialRegion")
    hasStep = iri("hasStep")
    stepOf = iri("stepOf")
    nextStep = iri("nextStep")
    stepAtPlace = iri("stepAtPlace")
    stepDuring = iri("stepDuring")
    stepHasSegment = iri("stepHasSegment")
    segmentOfStep = iri("segmentOfStep")
    segmentRegion = iri("segmentRegion")
    regionOfSegment = iri("regionOfSegment")
    followedBy = iri("followedBy")
    followsItinerary = iri("followsItinerary")
    forMove = iri("forMove")
    hasItinerary = iri("hasItinerary")
    hasActor = iri("hasActor")
    duringInterval = iri("duringInterval")
    hasBeginning = iri("hasBeginning")
    hasEnd = iri("hasEnd")


INTERIOR_SHARING = frozenset({"PO", "EQ", "TPP", "TPPi", "NTPP", "NTPPi"})
TEMPORAL_OVERLAP = frozenset({
    "overlaps", "overlappedBy", "starts", "startedBy", "during", "contains",
    "finishes", "finishedBy", "equalsInterval",
})
TEMPORAL_SEPARATION = frozenset({"before", "after", "meets", "metBy"})
MOVE_CONTAINMENT = frozenset({"contains", "startedBy", "finishedBy", "equalsInterval"})


@dataclass(frozen=True)
class ItineraryIssue:
    severity: str
    code: str
    message: str
    focus: Any | None = None


@dataclass(frozen=True)
class RiskAssessment:
    robot_a: Any
    robot_b: Any
    itinerary_a: Any
    itinerary_b: Any
    step_a: Any
    step_b: Any
    place_a: Any | None
    place_b: Any | None
    segment_a: Any | None
    segment_b: Any | None
    region_a: Any | None
    region_b: Any | None
    spatial_relations: frozenset[str]
    temporal_relations: frozenset[str]
    classification: str
    explanation: str


@dataclass
class ItineraryRiskReport:
    issues: list[ItineraryIssue] = field(default_factory=list)
    assessments: list[RiskAssessment] = field(default_factory=list)
    excluded_same_robot: list[tuple[Any, Any, Any]] = field(default_factory=list)
    shacl_conforms: bool = True
    spatial_network_consistent: bool = True
    temporal_network_consistent: bool = True

    @property
    def errors(self) -> list[ItineraryIssue]:
        return [issue for issue in self.issues if issue.severity == "error"]

    @property
    def unknowns(self) -> list[ItineraryIssue]:
        return [issue for issue in self.issues if issue.severity == "unknown"]

    @property
    def conforms(self) -> bool:
        return self.shacl_conforms and not self.errors and not self.unknowns


@dataclass(frozen=True)
class _TimeInterval:
    node: Any
    start: datetime
    end: datetime


@dataclass(frozen=True)
class _Step:
    node: Any
    place: Any | None
    interval_node: Any
    interval: _TimeInterval | None
    segments: tuple[Any, ...]


@dataclass(frozen=True)
class _Route:
    itinerary: Any
    robot: Any
    steps: tuple[_Step, ...]


class _Analyzer:
    def __init__(
        self,
        graph: Graph,
        report: ItineraryRiskReport,
        temporal: QualitativeNetwork,
        spatial: QualitativeNetwork,
        timestamp_property: URIRef,
    ):
        self.graph = graph
        self.report = report
        self.temporal = temporal
        self.spatial = spatial
        self.timestamp_property = timestamp_property
        self.time_cache: dict[Any, datetime | None] = {}
        self.interval_cache: dict[Any, _TimeInterval | None] = {}

    def issue(self, severity: str, code: str, message: str, focus: Any | None = None) -> None:
        self.report.issues.append(ItineraryIssue(severity, code, message, focus))

    def typed_as(self, node: Any, class_iri: URIRef) -> bool:
        seen: set[Any] = set()
        todo = list(self.graph.objects(node, RDF.type))
        while todo:
            cls = todo.pop()
            if cls == class_iri:
                return True
            if cls in seen:
                continue
            seen.add(cls)
            todo.extend(self.graph.objects(cls, RDFS.subClassOf))
        return False

    def timestamp(self, point: Any, focus: Any) -> datetime | None:
        if point in self.time_cache:
            return self.time_cache[point]
        values = list(self.graph.objects(point, self.timestamp_property))
        if len(values) != 1 or not isinstance(values[0], Literal):
            self.issue("unknown", "timestamp_unknown", "Timepoint has no unique dateTimeStamp.", focus)
            self.time_cache[point] = None
            return None
        value = values[0]
        if value.datatype not in (XSD.dateTime, URIRef(str(XSD) + "dateTimeStamp"), URIRef(OWL_TIME + "dateTime")):
            self.issue("error", "timestamp_invalid_datatype", "Timepoint timestamp must be an xsd:dateTime value.", point)
            self.time_cache[point] = None
            return None
        try:
            result = value.toPython()
            if not isinstance(result, datetime):
                result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            if result.tzinfo is None or result.utcoffset() is None:
                self.issue("error", "timestamp_timezone_missing", "Timepoint timestamp must have a timezone.", point)
                self.time_cache[point] = None
                return None
            result = result.astimezone(timezone.utc)
            self.time_cache[point] = result
            return result
        except (ValueError, OverflowError):
            self.issue("error", "timestamp_invalid", f"Invalid timestamp {value}.", point)
            self.time_cache[point] = None
            return None

    def interval(self, node: Any, focus: Any) -> _TimeInterval | None:
        if node in self.interval_cache:
            return self.interval_cache[node]
        beginnings = list(self.graph.objects(node, V.hasBeginning))
        endings = list(self.graph.objects(node, V.hasEnd))
        if len(beginnings) != 1 or len(endings) != 1:
            self.issue("unknown", "interval_endpoints_unknown", "Interval needs one beginning and one end to compare concrete times.", focus)
            self.interval_cache[node] = None
            return None
        start, end = self.timestamp(beginnings[0], node), self.timestamp(endings[0], node)
        if start is None or end is None:
            self.interval_cache[node] = None
            return None
        if start >= end:
            self.issue("error", "invalid_interval", "Interval beginning must be earlier than its end.", node)
            self.interval_cache[node] = None
            return None
        result = _TimeInterval(node, start, end)
        self.interval_cache[node] = result
        return result

    def _robot_for(self, itinerary: Any) -> set[Any]:
        followers = {
            actor for actor in self.graph.objects(itinerary, V.followedBy)
            if self.typed_as(actor, V.Robot)
        }
        followers.update(
            actor for actor in self.graph.subjects(V.followsItinerary, itinerary)
            if self.typed_as(actor, V.Robot)
        )
        moves = set(self.graph.objects(itinerary, V.forMove))
        moves.update(self.graph.subjects(V.hasItinerary, itinerary))
        move_robots_by_event: list[set[Any]] = []
        for move in moves:
            actors = {
                actor for actor in self.graph.objects(move, V.hasActor)
                if self.typed_as(actor, V.Robot)
            }
            move_robots_by_event.append(actors)
            if followers and actors and not (followers & actors):
                self.issue("error", "move_robot_mismatch", "The associated MoveEvent actor does not follow this itinerary.", move)
        robots = set(followers)
        if not robots:
            for actors in move_robots_by_event:
                robots.update(actors)
        if not robots:
            self.issue("unknown", "itinerary_robot_unknown", "No Robot is established through followedBy or an associated MoveEvent.", itinerary)
        return robots

    def _ordered_steps(self, itinerary: Any) -> tuple[Any, ...]:
        steps = set(self.graph.objects(itinerary, V.hasStep))
        steps.update(self.graph.subjects(V.stepOf, itinerary))
        members = set(steps)
        first = [
            step for step in members
            if not any(previous in members for previous in self.graph.subjects(V.nextStep, step))
        ]
        if len(first) != 1:
            return tuple(sorted(members, key=str))
        ordered: list[Any] = []
        current = first[0]
        seen: set[Any] = set()
        while current in members and current not in seen:
            ordered.append(current)
            seen.add(current)
            next_steps = list(self.graph.objects(current, V.nextStep))
            if len(next_steps) != 1:
                break
            current = next_steps[0]
        return tuple(ordered)

    def _segments(self, step: Any) -> tuple[Any, ...]:
        segments = set(self.graph.objects(step, V.stepHasSegment))
        segments.update(self.graph.subjects(V.segmentOfStep, step))
        return tuple(sorted(segments, key=str))

    def _step(self, node: Any) -> _Step:
        places = list(self.graph.objects(node, V.stepAtPlace))
        interval_nodes = list(self.graph.objects(node, V.stepDuring))
        interval_node = interval_nodes[0] if len(interval_nodes) == 1 else None
        if interval_node is None:
            self.issue("unknown", "step_interval_unknown", "Step does not identify one temporal interval.", node)
            interval = None
        else:
            interval = self.interval(interval_node, node)
        if not places:
            self.issue("unknown", "step_place_unknown", "Step has no stepAtPlace value.", node)
        return _Step(node, places[0] if len(places) == 1 else None, interval_node, interval, self._segments(node))

    def routes(self) -> list[_Route]:
        routes: list[_Route] = []
        itineraries = set(self.graph.subjects(RDF.type, V.Itinerary))
        for itinerary in sorted(itineraries, key=str):
            ordered = self._ordered_steps(itinerary)
            steps = tuple(self._step(node) for node in ordered)
            for robot in sorted(self._robot_for(itinerary), key=str):
                routes.append(_Route(itinerary, robot, steps))
        return routes

    def relation_set(self, network: QualitativeNetwork, left: Any, right: Any) -> frozenset[str]:
        return network.candidates(left, right)

    def temporal_relations(self, left: _Step, right: _Step) -> frozenset[str]:
        candidates = self.relation_set(self.temporal, left.interval_node, right.interval_node)
        if left.interval is not None and right.interval is not None:
            actual = classify_intervals(left.interval.start, left.interval.end, right.interval.start, right.interval.end)
            if actual not in candidates:
                self.issue("error", "timestamp_allen_conflict", "Concrete timestamps contradict asserted or inferred Allen constraints.", (left.node, right.node))
                return frozenset()
            return frozenset({actual})
        return candidates

    def check_temporal_structure(self, itineraries: set[Any]) -> None:
        for itinerary in itineraries:
            ordered = self._ordered_steps(itinerary)
            built = [self._step(step) for step in ordered]
            for previous, current in zip(built, built[1:]):
                candidates = self.temporal_relations(previous, current)
                if not candidates:
                    continue
                if previous.interval is not None and current.interval is not None:
                    if previous.interval.end > current.interval.start:
                        self.issue("error", "step_time_order_violation", "Consecutive step intervals overlap or are out of order.", (previous.node, current.node))
                elif candidates.isdisjoint({"before", "meets"}):
                    self.issue("error", "step_time_order_violation", "Allen relations exclude before and meets for consecutive steps.", (previous.node, current.node))
                elif not candidates <= {"before", "meets"}:
                    self.issue("unknown", "step_time_order_unknown", "Consecutive steps may be ordered, but the Allen candidates do not determine it.", (previous.node, current.node))

    def check_move_compatibility(self, itineraries: set[Any]) -> None:
        for itinerary in itineraries:
            move_nodes = set(self.graph.objects(itinerary, V.forMove))
            move_nodes.update(self.graph.subjects(V.hasItinerary, itinerary))
            for move in move_nodes:
                move_intervals = list(self.graph.objects(move, V.duringInterval))
                if len(move_intervals) != 1:
                    self.issue("unknown", "move_interval_unknown", "Associated MoveEvent needs one interval for compatibility checking.", move)
                    continue
                move_node = move_intervals[0]
                move_interval = self.interval(move_node, move)
                for step_node in self._ordered_steps(itinerary):
                    step_intervals = list(self.graph.objects(step_node, V.stepDuring))
                    if len(step_intervals) != 1:
                        continue
                    step = _Step(step_node, None, step_intervals[0], self.interval(step_intervals[0], step_node), ())
                    if move_interval is not None and step.interval is not None:
                        if step.interval.start < move_interval.start or step.interval.end > move_interval.end:
                            self.issue("error", "step_outside_move", "Step interval is not contained by its associated MoveEvent interval.", (step_node, move))
                        continue
                    candidates = self.temporal.candidates(move_node, step.interval_node)
                    if candidates.isdisjoint(MOVE_CONTAINMENT):
                        self.issue("error", "step_outside_move", "Allen candidates exclude containment by the associated MoveEvent.", (step_node, move))
                    elif not candidates <= MOVE_CONTAINMENT:
                        self.issue("unknown", "move_compatibility_unknown", "The step may be contained by the move, but Allen candidates do not settle compatibility.", (step_node, move))

    def segment_regions(self, step: _Step) -> list[tuple[Any | None, Any | None]]:
        if not step.segments:
            self.issue("unknown", "step_segment_unknown", "Step has no route segment; spatial overlap cannot be determined.", step.node)
            return [(None, None)]
        result: list[tuple[Any | None, Any | None]] = []
        for segment in step.segments:
            regions = set(self.graph.objects(segment, V.segmentRegion))
            regions.update(self.graph.subjects(V.regionOfSegment, segment))
            if not regions:
                self.issue("unknown", "segment_region_unknown", "Route segment has no associated SpatialRegion.", segment)
                result.append((segment, None))
            else:
                for region in sorted(regions, key=str):
                    if not self.typed_as(region, V.SpatialRegion):
                        self.issue("unknown", "region_type_unknown", "Route segment region is not established as a SpatialRegion.", region)
                    result.append((segment, region))
        return result

    def spatial_candidates(self, region_a: Any | None, region_b: Any | None) -> frozenset[str]:
        if region_a is None or region_b is None:
            return frozenset(RCC8_RELATIONS)
        return self.spatial.candidates(region_a, region_b)

    def classify(
        self, spatial: frozenset[str], temporal: frozenset[str]
    ) -> tuple[str, str]:
        if not spatial or not temporal:
            return "inconsistent", "At least one qualitative relation network has no candidates."
        if temporal <= TEMPORAL_SEPARATION:
            return "no_risk", "Allen relations establish before, after, meets, or metBy; there is no positive-duration temporal overlap."
        if spatial == frozenset({"DC"}):
            return "no_risk", "RCC8 establishes DC, so the route regions are spatially separated."

        temporal_definite = temporal <= TEMPORAL_OVERLAP
        temporal_possible = bool(temporal & TEMPORAL_OVERLAP)
        if not temporal_possible:
            return "no_risk", "Temporal candidates exclude positive-duration overlap."

        if spatial == frozenset({"EC"}):
            if temporal_definite:
                return "boundary_contact", "RCC8 establishes EC boundary contact and the intervals overlap; this is reported separately from shared-interior risk."
            return "possible_boundary_contact", "EC boundary contact is established, but positive-duration temporal overlap remains uncertain."
        if spatial and spatial <= {"DC", "EC"} and "EC" in spatial:
            return "possible_boundary_contact", "Only disconnection or boundary contact is possible; no shared-interior relation is possible."

        spatial_definite = spatial <= INTERIOR_SHARING
        spatial_possible = bool(spatial & INTERIOR_SHARING)
        if spatial_definite and temporal_definite:
            return "confirmed_potential_collision_risk", "RCC8 establishes shared interior and Allen/timestamps establish positive-duration overlap; this is a risk indicator, not a physical-collision prediction."
        if spatial_possible:
            if spatial_definite:
                return "possible_potential_collision_risk", "Spatial sharing is established, but positive-duration temporal overlap is not determined."
            if temporal_definite:
                return "possible_potential_collision_risk", "Temporal overlap is established, but RCC8 candidates include both shared and non-shared configurations."
            return "possible_potential_collision_risk", "Both dimensions retain candidates compatible with shared space and positive-duration overlap."
        return "no_risk", "RCC8 candidates exclude shared-interior route regions."

    def compare(self, routes: list[_Route]) -> None:
        for index, left_route in enumerate(routes):
            for right_route in routes[index + 1:]:
                if left_route.robot == right_route.robot:
                    self.report.excluded_same_robot.append((left_route.robot, left_route.itinerary, right_route.itinerary))
                    continue
                for left_step in left_route.steps:
                    for right_step in right_route.steps:
                        temporal = self.temporal_relations(left_step, right_step)
                        left_segment_regions = self.segment_regions(left_step)
                        right_segment_regions = self.segment_regions(right_step)
                        for segment_a, region_a in left_segment_regions:
                            for segment_b, region_b in right_segment_regions:
                                spatial = self.spatial_candidates(region_a, region_b)
                                classification, explanation = self.classify(spatial, temporal)
                                self.report.assessments.append(RiskAssessment(
                                    left_route.robot, right_route.robot,
                                    left_route.itinerary, right_route.itinerary,
                                    left_step.node, right_step.node,
                                    left_step.place, right_step.place,
                                    segment_a, segment_b, region_a, region_b,
                                    spatial, temporal, classification, explanation,
                                ))


def _load_shapes() -> Graph:
    graph = Graph()
    shape_dir = Path(__file__).resolve().parents[1] / "shacl"
    for name in ("itineraries-shapes.ttl", "events-shapes.ttl"):
        graph.parse(shape_dir / name, format="turtle")
    return graph


def analyze_itinerary_overlaps(
    graph: Graph,
    *,
    shacl_graph: Graph | None = None,
    timestamp_property: URIRef = TIME_STAMP,
) -> ItineraryRiskReport:
    """Validate itinerary structure and assess route-region/time overlap.

    SHACL checks the existing itinerary ownership, ordering, cycle, and
    reachability constraints. Concrete timezone-qualified timestamps are used
    when present; otherwise the existing Allen candidate network is used.
    Missing spatial assertions leave RCC8 at the universal candidate set.
    Neither input RDF triples nor SHACL shapes are mutated.
    """
    report = ItineraryRiskReport()
    shapes = shacl_graph if shacl_graph is not None else _load_shapes()
    conforms, validation_graph, validation_text = validate_shacl(
        graph, shacl_graph=shapes, inference="none", advanced=True
    )
    report.shacl_conforms = bool(conforms)
    if not conforms:
        results = list(validation_graph.subjects(RDF.type, SH.ValidationResult))
        for result in results:
            messages = list(validation_graph.objects(result, SH.resultMessage))
            focus = next(iter(validation_graph.objects(result, SH.focusNode)), None)
            report.issues.append(ItineraryIssue(
                "error", "shacl_violation",
                str(messages[0]) if messages else validation_text.strip(), focus,
            ))
        # Structure must pass before comparisons are meaningful.
        return report

    networks = load_qualitative_networks(graph)
    report.temporal_network_consistent = networks.temporal.path_consistency()
    report.spatial_network_consistent = networks.spatial.path_consistency()
    if not report.temporal_network_consistent:
        report.issues.append(ItineraryIssue("error", "allen_network_inconsistent", "Allen interval assertions are contradictory."))
    if not report.spatial_network_consistent:
        report.issues.append(ItineraryIssue("error", "rcc8_network_inconsistent", "RCC8 spatial assertions are contradictory."))
    if not report.temporal_network_consistent or not report.spatial_network_consistent:
        return report

    analyzer = _Analyzer(graph, report, networks.temporal, networks.spatial, timestamp_property)
    itineraries = set(graph.subjects(RDF.type, V.Itinerary))
    # Concrete interval validation and qualitative interval ordering / move
    # containment are additional to, rather than duplicates of, SHACL.
    for point in graph.subjects(RDF.type, iri("Timepoint")):
        analyzer.timestamp(point, point)
    for interval in graph.subjects(RDF.type, V.Interval):
        analyzer.interval(interval, interval)
    analyzer.check_temporal_structure(itineraries)
    analyzer.check_move_compatibility(itineraries)
    if report.errors:
        return report
    analyzer.compare(analyzer.routes())
    return report


__all__ = [
    "ItineraryIssue", "ItineraryRiskReport", "RiskAssessment",
    "analyze_itinerary_overlaps", "INTERIOR_SHARING", "TEMPORAL_OVERLAP",
]
