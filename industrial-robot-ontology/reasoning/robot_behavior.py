"""Bounded-scenario validation and state derivation for robot event histories.

The RDF graph is treated as immutable input. Missing facts are reported as
insufficient information; they are not inferred false under OWL's open-world
semantics. See ``docs/robot_behavior.md`` for the temporal conventions.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from rdflib import Graph, Literal, RDF, RDFS, URIRef
from rdflib.namespace import XSD


IRO = "https://example.org/industrial-robot-ontology#"
OWL_TIME = "http://www.w3.org/2006/time#"
TIME_STAMP = URIRef(OWL_TIME + "inXSDDateTimeStamp")


def term(local: str) -> URIRef:
    return URIRef(IRO + local)


CLASSES = {
    name: term(name)
    for name in (
        "Robot", "PhysicalObject", "PickEvent", "MoveEvent", "ReleaseEvent",
        "RobotLocation", "LocationAssertion", "HoldingEpisode",
        "AvailabilityEpisode", "Timepoint", "Interval",
    )
}
PROPERTIES = {
    name: term(name)
    for name in (
        "hasActor", "pickedObject", "releasedObject", "fromPlace", "toPlace",
        "duringInterval", "atTimepoint", "occursAt", "locationOfEntity",
        "atPlace", "validDuring", "heldByRobot", "heldObject", "holdingDuring",
        "availabilityOfObject", "availableAt", "availableDuring", "hasBeginning",
        "hasEnd",
    )
}


@dataclass(frozen=True)
class ValidationIssue:
    severity: str  # "error" is a definite bounded-scenario violation; "unknown" is incomplete data.
    code: str
    message: str
    focus: Any | None = None


@dataclass(frozen=True)
class DerivedFact:
    """A proposed state fact; never inserted into the source RDF graph."""

    kind: str
    subject: Any
    values: tuple[Any, ...]
    source: Any | None = None


@dataclass
class BehaviorReport:
    """Explicit-input summary, derived facts, and separate validation outcomes."""

    explicit_triple_count: int
    explicit_triples: tuple[tuple[Any, Any, Any], ...] = ()
    derived_facts: list[DerivedFact] = field(default_factory=list)
    errors: list[ValidationIssue] = field(default_factory=list)
    unknowns: list[ValidationIssue] = field(default_factory=list)

    @property
    def conforms(self) -> bool:
        return not self.errors and not self.unknowns

    @property
    def has_violations(self) -> bool:
        return bool(self.errors)


@dataclass(frozen=True)
class _Interval:
    node: Any
    start: datetime
    end: datetime


@dataclass(frozen=True)
class _Location:
    assertion: Any
    entity: Any
    place: Any
    interval: _Interval


@dataclass(frozen=True)
class _Episode:
    node: Any
    entity: Any
    place: Any | None
    interval: _Interval


@dataclass(frozen=True)
class _Action:
    node: Any
    kind: str
    robot: Any
    obj: Any
    place: Any | None
    time: datetime


@dataclass(frozen=True)
class _Move:
    node: Any
    robot: Any
    origin: Any
    destination: Any
    start: datetime
    end: datetime


class _History:
    def __init__(self, graph: Graph, report: BehaviorReport, timestamp_property: URIRef):
        self.graph = graph
        self.report = report
        self.timestamp_property = timestamp_property
        self.intervals: dict[Any, _Interval | None] = {}
        self.locations: list[_Location] = []
        self.holding: list[_Episode] = []
        self.availability: list[_Episode] = []
        self.actions: list[_Action] = []
        self.moves: list[_Move] = []
        self.robot_transitions: list[tuple[Any, datetime, Any]] = []
        self.timestamp_values: dict[Any, datetime | None] = {}

    def issue(self, severity: str, code: str, message: str, focus: Any | None = None) -> None:
        issue = ValidationIssue(severity, code, message, focus)
        (self.report.errors if severity == "error" else self.report.unknowns).append(issue)

    def one(
        self, subject: Any, prop: str, *, required: bool = True,
        multiple_is_unknown: bool = False,
    ) -> Any | None:
        values = sorted(self.graph.objects(subject, PROPERTIES[prop]), key=str)
        if len(values) > 1:
            severity = "unknown" if multiple_is_unknown else "error"
            code = "ambiguous_value" if multiple_is_unknown else "multiple_values"
            self.issue(severity, code, f"Cannot select one {prop} value from {len(values)} values.", subject)
            return None
        if not values:
            if required:
                self.issue("unknown", "missing_value", f"Missing required {prop} value.", subject)
            return None
        return values[0]

    def action_robot(self, event: Any) -> Any | None:
        actors = list(self.graph.objects(event, PROPERTIES["hasActor"]))
        if not actors:
            self.issue("unknown", "missing_value", "Action has no hasActor value.", event)
            return None
        robots = [actor for actor in actors if self.typed(actor, "Robot")]
        if len(robots) == 1:
            return robots[0]
        if len(robots) > 1 or len(actors) > 1:
            self.issue("unknown", "ambiguous_action_actors", "The graph does not identify one robot responsible for this action.", event)
            return None
        self.require_type(actors[0], "Robot", event)
        return None

    def typed(self, node: Any, class_name: str) -> bool:
        """Check explicit type or an available rdfs:subClassOf path."""
        target = CLASSES[class_name]
        seen: set[Any] = set()
        todo = [value for value in self.graph.objects(node, RDF.type)]
        while todo:
            cls = todo.pop()
            if cls == target:
                return True
            if cls in seen:
                continue
            seen.add(cls)
            todo.extend(self.graph.objects(cls, RDFS.subClassOf))
        return False

    def require_type(self, node: Any, class_name: str, focus: Any) -> bool:
        if self.typed(node, class_name):
            return True
        self.issue(
            "unknown", "required_type_unknown",
            f"The graph does not establish that {node} is a {class_name}.", focus,
        )
        return False

    def timestamp(self, node: Any, focus: Any) -> datetime | None:
        if node in self.timestamp_values:
            return self.timestamp_values[node]
        values = list(self.graph.objects(node, self.timestamp_property))
        if len(values) != 1 or not isinstance(values[0], Literal):
            self.issue("unknown", "timestamp_missing", "A unique dateTimeStamp is required.", focus)
            self.timestamp_values[node] = None
            return None
        lit = values[0]
        if lit.datatype not in (XSD.dateTime, URIRef(str(XSD) + "dateTimeStamp"), URIRef(OWL_TIME + "dateTime")):
            self.issue("error", "timestamp_not_datetime", "Timestamp must be an xsd:dateTime literal.", focus)
            self.timestamp_values[node] = None
            return None
        try:
            dt = lit.toPython()
            if not isinstance(dt, datetime):
                dt = datetime.fromisoformat(str(lit).replace("Z", "+00:00"))
            if dt.tzinfo is None or dt.utcoffset() is None:
                self.issue("error", "timezone_required", "Timestamp must include a timezone.", focus)
                self.timestamp_values[node] = None
                return None
            result = dt.astimezone(timezone.utc)
            self.timestamp_values[node] = result
            return result
        except (ValueError, OverflowError):
            self.issue("error", "invalid_timestamp", f"Invalid timestamp: {lit}", focus)
            self.timestamp_values[node] = None
            return None

    def interval(self, node: Any, focus: Any) -> _Interval | None:
        if node in self.intervals:
            return self.intervals[node]
        if not self.typed(node, "Interval"):
            self.issue("unknown", "interval_not_typed", "Referenced resource is not known as an Interval.", focus)
        start_node = self.one(node, "hasBeginning")
        end_node = self.one(node, "hasEnd")
        if start_node is None or end_node is None:
            self.intervals[node] = None
            return None
        start = self.timestamp(start_node, node)
        end = self.timestamp(end_node, node)
        if start is None or end is None:
            self.intervals[node] = None
            return None
        if start >= end:
            self.issue("error", "invalid_interval", "Interval start must be strictly earlier than end.", node)
            self.intervals[node] = None
            return None
        result = _Interval(node, start, end)
        self.intervals[node] = result
        return result

    def extract_episodes(self) -> None:
        location_nodes = set(self.graph.subjects(RDF.type, CLASSES["LocationAssertion"]))
        location_nodes.update(self.graph.subjects(RDF.type, CLASSES["RobotLocation"]))
        for node in location_nodes:
            entity = self.one(node, "locationOfEntity")
            place = self.one(node, "atPlace")
            interval_node = self.one(node, "validDuring")
            interval = self.interval(interval_node, node) if interval_node else None
            if entity is not None and place is not None and interval is not None:
                self.locations.append(_Location(node, entity, place, interval))

        for node in self.graph.subjects(RDF.type, CLASSES["HoldingEpisode"]):
            robot = self.one(node, "heldByRobot")
            obj = self.one(node, "heldObject")
            interval_node = self.one(node, "holdingDuring")
            interval = self.interval(interval_node, node) if interval_node else None
            if robot is not None and obj is not None and interval is not None:
                self.holding.append(_Episode(node, obj, None, interval))

        for node in self.graph.subjects(RDF.type, CLASSES["AvailabilityEpisode"]):
            obj = self.one(node, "availabilityOfObject")
            place = self.one(node, "availableAt")
            interval_node = self.one(node, "availableDuring")
            interval = self.interval(interval_node, node) if interval_node else None
            if obj is not None and place is not None and interval is not None:
                self.availability.append(_Episode(node, obj, place, interval))

    def location_at(self, entity: Any, at: datetime) -> tuple[Any | None, bool]:
        matching = [x.place for x in self.locations if x.entity == entity and x.interval.start <= at < x.interval.end]
        if matching:
            places = set(matching)
            if len(places) > 1:
                return None, True
            return next(iter(places)), True
        prior = [entry for entry in self.robot_transitions if entry[0] == entity and entry[1] <= at]
        if prior:
            return max(prior, key=lambda entry: entry[1])[2], True
        return None, False

    def explicit_location_at(self, entity: Any, at: datetime) -> tuple[Any | None, bool]:
        matches = [x.place for x in self.locations if x.entity == entity and x.interval.start <= at < x.interval.end]
        if not matches:
            return None, False
        places = set(matches)
        return (next(iter(places)), True) if len(places) == 1 else (None, True)

    def extract_events(self) -> None:
        for cls_name, kind, object_prop in (
            ("PickEvent", "pick", "pickedObject"),
            ("ReleaseEvent", "release", "releasedObject"),
        ):
            for node in self.graph.subjects(RDF.type, CLASSES[cls_name]):
                robot = self.action_robot(node)
                obj = self.one(node, object_prop)
                time_node = self.one(node, "atTimepoint", multiple_is_unknown=True)
                place = self.one(node, "occursAt", required=False, multiple_is_unknown=True)
                at = self.timestamp(time_node, node) if time_node is not None else None
                if robot is None or obj is None or at is None:
                    continue
                if not self.require_type(obj, "PhysicalObject", node):
                    continue
                self.actions.append(_Action(node, kind, robot, obj, place, at))

        for node in self.graph.subjects(RDF.type, CLASSES["MoveEvent"]):
            robot = self.action_robot(node)
            origin = self.one(node, "fromPlace")
            destination = self.one(node, "toPlace")
            interval_node = self.one(node, "duringInterval", multiple_is_unknown=True)
            interval = self.interval(interval_node, node) if interval_node else None
            if robot is None or origin is None or destination is None or interval is None:
                continue
            self.moves.append(_Move(node, robot, origin, destination, interval.start, interval.end))

    def validate_static_constraints(self) -> None:
        # Conflicting locations are measured on half-open intervals.
        by_entity: dict[Any, list[_Location]] = defaultdict(list)
        for location in self.locations:
            by_entity[location.entity].append(location)
        for entity, values in by_entity.items():
            is_robot = self.typed(entity, "Robot") or any(
                node in set(self.graph.subjects(RDF.type, CLASSES["RobotLocation"]))
                for node in self.graph.subjects(PROPERTIES["locationOfEntity"], entity)
            )
            if not is_robot:
                continue
            for i, left in enumerate(values):
                for right in values[i + 1:]:
                    if left.place != right.place and max(left.interval.start, right.interval.start) < min(left.interval.end, right.interval.end):
                        self.issue("error", "conflicting_locations", "Different places are asserted during overlapping intervals.", entity)

        # Explicit holding episodes cannot overlap for different holders of the
        # same object. Availability cannot overlap a holding interval.
        for i, left in enumerate(self.holding):
            for right in self.holding[i + 1:]:
                if left.entity == right.entity and left.node != right.node:
                    left_robot = self.one(left.node, "heldByRobot", required=False)
                    right_robot = self.one(right.node, "heldByRobot", required=False)
                    if left_robot != right_robot and self.overlap(left.interval, right.interval):
                        self.issue("error", "multiple_holders", "An object is held by two robots during overlapping intervals.", left.entity)
            for available in self.availability:
                if left.entity == available.entity and self.overlap(left.interval, available.interval):
                    self.issue("error", "available_while_held", "An object is available while held during overlapping intervals.", left.entity)

    @staticmethod
    def overlap(left: _Interval, right: _Interval) -> bool:
        return max(left.start, right.start) < min(left.end, right.end)

    def check_place(
        self, entity: Any, at: datetime, expected: Any | None, focus: Any, role: str,
        fallback_place: Any | None = None,
    ) -> bool:
        if expected is None:
            self.issue("unknown", "event_place_missing", f"{role} place is not specified.", focus)
            return False
        actual, known = self.location_at(entity, at)
        if not known and fallback_place is not None:
            actual, known = fallback_place, True
        if not known:
            self.issue("unknown", "location_unknown", f"No location is known for {entity} at {at.isoformat()}.", focus)
            return False
        elif actual is None:
            self.issue("error", "conflicting_locations_at_time", f"Conflicting places are asserted for {entity} at the event time.", focus)
            return False
        elif actual != expected:
            self.issue("error", "wrong_event_place", f"{role} place does not match the asserted location {actual}.", focus)
            return False
        return True

    def run_events(self) -> None:
        for point in self.graph.subjects(RDF.type, CLASSES["Timepoint"]):
            self.timestamp(point, point)
        for interval in self.graph.subjects(RDF.type, CLASSES["Interval"]):
            self.interval(interval, interval)
        self.extract_episodes()
        self.extract_events()
        self.validate_static_constraints()

        actions_by_time: dict[datetime, list[_Action]] = defaultdict(list)
        move_starts: dict[datetime, list[_Move]] = defaultdict(list)
        move_ends: dict[datetime, list[_Move]] = defaultdict(list)
        for action in self.actions:
            actions_by_time[action.time].append(action)
        for move in self.moves:
            move_starts[move.start].append(move)
            move_ends[move.end].append(move)

        ambiguous_move_starts: set[Any] = set()
        for at, batch in move_starts.items():
            by_robot: dict[Any, list[_Move]] = defaultdict(list)
            for move in batch:
                by_robot[move.robot].append(move)
            for robot, robot_moves in by_robot.items():
                if len({(m.origin, m.destination) for m in robot_moves}) > 1:
                    ambiguous_move_starts.update(m.node for m in robot_moves)
                    self.issue("unknown", "simultaneous_moves_ambiguous", "Simultaneous moves by one robot specify different transitions.", robot)

        ambiguous_move_ends: set[Any] = set()
        for at, batch in move_ends.items():
            by_robot = defaultdict(list)
            for move in batch:
                by_robot[move.robot].append(move)
            for robot, robot_moves in by_robot.items():
                if len({m.destination for m in robot_moves}) > 1:
                    ambiguous_move_ends.update(m.node for m in robot_moves)
                    self.issue("unknown", "simultaneous_move_ends_ambiguous", "Simultaneous move completions by one robot specify different destinations.", robot)

        times = sorted(set(actions_by_time) | set(move_starts) | set(move_ends))
        held: dict[Any, Any] = {}  # object -> robot, reconstructed from actions in this bounded history
        picked_by: dict[Any, Any] = {}
        derived_holding_starts: dict[Any, tuple[Any, datetime, Any]] = {}
        known_robot_place: dict[Any, Any] = {}
        active_moves: dict[Any, list[_Move]] = defaultdict(list)

        valid_moves: set[Any] = set()
        carry_starts: dict[tuple[Any, Any], datetime] = {}

        for at in times:
            # A movement endpoint is reached at its end; destination is not
            # asserted for the interior of the half-open movement interval.
            for move in move_ends[at]:
                if move.node not in valid_moves:
                    continue
                if move.node not in ambiguous_move_ends:
                    explicit, known = self.explicit_location_at(move.robot, at)
                    if known and (explicit is None or explicit != move.destination):
                        self.issue("error", "wrong_move_destination", "Robot is not at the move destination at the interval end.", move.node)
                    elif not known:
                        self.report.derived_facts.append(DerivedFact("robot_location_transition", move.robot, (move.destination, at), move.node))
                    if not known or explicit == move.destination:
                        self.robot_transitions.append((move.robot, at, move.destination))
                        known_robot_place[move.robot] = move.destination
                for obj, holder in list(held.items()):
                    if holder == move.robot:
                        object_place, obj_known = self.location_at(obj, at)
                        if obj_known and object_place is not None and object_place != move.destination:
                            self.issue("error", "held_object_not_at_destination", "A held object is asserted away from the robot's movement destination.", move.node)
                        carried_from = carry_starts.pop((move.node, obj), None)
                        if carried_from is not None:
                            self.report.derived_facts.append(DerivedFact("carried_during_move", obj, (move.robot, carried_from, at, move.origin, move.destination), move.node))
                if move in active_moves[move.robot]:
                    active_moves[move.robot].remove(move)

            # Existing episodes establish the state immediately before an
            # event when their interval covers that left-limit. An episode
            # beginning exactly at this instant is applied after a matching pick.
            for ep in self.holding:
                if ep.interval.start < at <= ep.interval.end:
                    robot = self.one(ep.node, "heldByRobot", required=False)
                    if robot is not None:
                        prior = held.get(ep.entity)
                        if prior is not None and prior != robot:
                            self.issue("error", "multiple_holders", "Explicit holding episodes conflict with reconstructed holder state.", ep.entity)
                        held[ep.entity] = robot

            current_actions = actions_by_time[at]
            # Same-object point actions at a timestamp cannot be ordered from
            # RDF. Reject that batch as ambiguous rather than sorting by IRI.
            by_object: dict[Any, list[_Action]] = defaultdict(list)
            for action in current_actions:
                by_object[action.obj].append(action)
            ambiguous_nodes: set[Any] = set()
            for obj, batch in by_object.items():
                if len(batch) > 1:
                    ambiguous_nodes.update(x.node for x in batch)
                    self.issue("unknown", "simultaneous_object_actions", "Simultaneous actions on one object have no stated ordering.", obj)

            # Validate each action against the state immediately before the
            # timestamp's action batch. Nonconflicting object actions commute.
            valid_actions: list[_Action] = []
            for action in current_actions:
                if action.node in ambiguous_nodes:
                    continue
                errors_before, unknowns_before = len(self.report.errors), len(self.report.unknowns)
                self.check_place(action.robot, at, action.place, action.node, "event")
                if action.kind == "pick":
                    # Availability is an action precondition evaluated just
                    # before the punctual pick. Thus an episode ending at the
                    # pick instant is available on its left limit; the holding
                    # episode begins at that same boundary and does not overlap.
                    availability = [
                        ep for ep in self.availability
                        if ep.entity == action.obj and ep.interval.start <= at <= ep.interval.end
                    ]
                    if not availability:
                        self.issue("unknown", "availability_unknown", "No availability episode covers the pick time.", action.node)
                    elif not any(ep.place == action.place for ep in availability):
                        self.issue("error", "object_unavailable_at_pick", "Object is not available at the pick place and time.", action.node)
                    object_locations = [x.place for x in self.locations if x.entity == action.obj and x.interval.start <= at < x.interval.end]
                    fallback = action.place if not object_locations and any(ep.place == action.place for ep in availability) else None
                    self.check_place(action.obj, at, action.place, action.node, "object", fallback)
                    explicit = [ep for ep in self.holding if ep.entity == action.obj and self.one(ep.node, "heldByRobot", required=False) == action.robot]
                    if explicit and action.time not in [ep.interval.start for ep in explicit]:
                        self.issue("error", "holding_episode_start_mismatch", "HoldingEpisode must begin at the pick timestamp.", action.node)
                    holder = held.get(action.obj)
                    if holder is not None:
                        self.issue("error", "repeated_pick", "Object is already held; repeated pick is invalid.", action.node)
                        continue
                else:
                    holder = held.get(action.obj)
                    if holder is None:
                        self.issue("error", "release_without_pick", "No preceding valid pick leaves this object held.", action.node)
                        continue
                    if holder != action.robot:
                        self.issue("error", "release_by_wrong_robot", "The releasing robot is not the current holder.", action.node)
                        continue
                    if picked_by.get(action.obj) != action.robot:
                        self.issue("error", "release_without_preceding_pick", "No preceding PickEvent by this robot is present in the bounded history.", action.node)
                        continue
                    explicit = [ep for ep in self.holding if ep.entity == action.obj and self.one(ep.node, "heldByRobot", required=False) == action.robot]
                    if explicit and action.time not in [ep.interval.end for ep in explicit]:
                        self.issue("error", "holding_episode_end_mismatch", "HoldingEpisode must end at the release timestamp.", action.node)
                    starting_availability = [ep for ep in self.availability if ep.entity == action.obj and ep.interval.start == action.time]
                    if starting_availability and not any(ep.place == action.place for ep in starting_availability):
                        self.issue("error", "release_availability_place_mismatch", "AvailabilityEpisode beginning at release names another place.", action.node)
                    # Holding establishes co-location with the robot at release;
                    # intermediate route positions remain unknown.
                if len(self.report.errors) == errors_before and len(self.report.unknowns) == unknowns_before:
                    valid_actions.append(action)

            for action in valid_actions:
                if action.kind == "pick":
                    held[action.obj] = action.robot
                    picked_by[action.obj] = action.robot
                    explicit = [ep for ep in self.holding if ep.entity == action.obj and self.one(ep.node, "heldByRobot", required=False) == action.robot]
                    if not explicit:
                        derived_holding_starts[action.obj] = (action.robot, action.time, action.node)
                    for move in active_moves[action.robot]:
                        carry_starts[(move.node, action.obj)] = action.time
                else:
                    del held[action.obj]
                    explicit = [ep for ep in self.holding if ep.entity == action.obj and self.one(ep.node, "heldByRobot", required=False) == action.robot]
                    if not explicit:
                        started = derived_holding_starts.pop(action.obj, None)
                        if started is not None:
                            self.report.derived_facts.append(DerivedFact("holding_episode", action.obj, (started[0], started[1], action.time), action.node))
                    self.report.derived_facts.append(DerivedFact("held_object_at_release_place", action.obj, (action.robot, action.place, at), action.node))
                    for move in active_moves[action.robot]:
                        carried_from = carry_starts.pop((move.node, action.obj), None)
                        if carried_from is not None:
                            self.report.derived_facts.append(DerivedFact("carried_during_move", action.obj, (action.robot, carried_from, at, move.origin, move.destination), move.node))
                    starting_availability = [ep for ep in self.availability if ep.entity == action.obj and ep.interval.start == action.time]
                    if not starting_availability:
                        self.report.derived_facts.append(DerivedFact("availability_episode", action.obj, (action.place, action.time, None), action.node))

            # A move begins only after same-time point actions have been
            # checked at the origin. Its destination applies at its end.
            for move in move_starts[at]:
                if move.node in ambiguous_move_starts:
                    continue
                errors_before, unknowns_before = len(self.report.errors), len(self.report.unknowns)
                explicit, known = self.location_at(move.robot, at)
                if known and (explicit is None or explicit != move.origin):
                    self.issue("error", "wrong_move_origin", "Robot is not at the move origin at the interval start.", move.node)
                elif not known and known_robot_place.get(move.robot) is None:
                    self.issue("unknown", "move_origin_unknown", "Robot location at movement start cannot be verified.", move.node)
                elif known_robot_place.get(move.robot) is not None and known_robot_place[move.robot] != move.origin:
                    self.issue("error", "wrong_move_origin", "Move origin conflicts with the latest derived robot location.", move.node)
                if len(self.report.errors) == errors_before and len(self.report.unknowns) == unknowns_before:
                    valid_moves.add(move.node)
                    active_moves[move.robot].append(move)
                    for obj, holder in held.items():
                        if holder == move.robot:
                            carry_starts[(move.node, obj)] = at

        # Event histories must be complete enough to pair every release with
        # an earlier pick. A still-held object is allowed and yields an open
        # episode rather than a fabricated end time.
        for obj, robot in held.items():
            self.report.derived_facts.append(DerivedFact("object_held_at_history_end", obj, (robot,), None))
            started = derived_holding_starts.get(obj)
            if started is not None:
                self.report.derived_facts.append(DerivedFact("holding_episode", obj, (robot, started[1], None), started[2]))

        # Derived pick/release episodes must not overlap explicit availability.
        for fact in self.report.derived_facts:
            if fact.kind != "holding_episode":
                continue
            obj, start, end = fact.subject, fact.values[1], fact.values[2]
            if start is None:
                continue
            for available in self.availability:
                if available.entity == obj and max(start, available.interval.start) < min(
                    end if end is not None else available.interval.end,
                    available.interval.end,
                ):
                    self.issue("error", "available_while_held", "An object is available while held during overlapping intervals.", obj)


def validate_robot_history(
    graph: Graph,
    *,
    timestamp_property: URIRef = TIME_STAMP,
) -> BehaviorReport:
    """Validate a bounded robot event history and return separate inferences.

    Pass a graph containing explicit data facts and, where RDFS subclass-based
    type recognition is desired, the relevant ontology triples. The function
    never changes ``graph``. By default, timepoints use the standard OWL-Time
    ``inXSDDateTimeStamp`` property.
    """
    report = BehaviorReport(explicit_triple_count=len(graph), explicit_triples=tuple(graph))
    _History(graph, report, timestamp_property).run_events()
    return report
