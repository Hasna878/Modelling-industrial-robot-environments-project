from datetime import datetime, timezone
import unittest

from rdflib import Graph, Literal, Namespace, RDF
from rdflib.namespace import XSD

from reasoning.robot_behavior import TIME_STAMP, validate_robot_history


I = Namespace("https://example.org/industrial-robot-ontology#")
OT = Namespace("http://www.w3.org/2006/time#")
BASE = datetime(2025, 1, 1, tzinfo=timezone.utc)


class Scenario:
    def __init__(self):
        self.g = Graph()
        self.robot = I.robot
        self.obj = I.box
        self.origin = I.origin
        self.destination = I.destination
        self.other = I.other
        self.g.add((self.robot, RDF.type, I.Robot))
        self.g.add((self.obj, RDF.type, I.PhysicalObject))
        for place in (self.origin, self.destination, self.other):
            self.g.add((place, RDF.type, I.Place))
        self._counter = 0

    def at(self, offset, *, name=None, timezone_text="Z"):
        self._counter += 1
        point = I[name or f"t{self._counter}"]
        self.g.add((point, RDF.type, I.Timepoint))
        from datetime import timedelta
        dt = BASE + timedelta(seconds=offset)
        lexical = dt.isoformat(timespec="microseconds").replace("+00:00", "")
        lexical = lexical.rstrip("0").rstrip(".") + timezone_text
        self.g.add((point, TIME_STAMP, Literal(lexical, datatype=XSD.dateTime)))
        return point

    def interval(self, start, end, *, name="interval"):
        node = I[name]
        self.g.add((node, RDF.type, I.Interval))
        self.g.add((node, I.hasBeginning, start))
        self.g.add((node, I.hasEnd, end))
        return node

    def location(self, entity, place, start, end, *, name, robot=False):
        node = I[name]
        self.g.add((node, RDF.type, I.RobotLocation if robot else I.LocationAssertion))
        self.g.add((node, I.locationOfEntity, entity))
        self.g.add((node, I.atPlace, place))
        self.g.add((node, I.validDuring, self.interval(start, end, name=f"{name}Interval")))
        return node

    def availability(self, place, start, end, *, name="availability"):
        node = I[name]
        self.g.add((node, RDF.type, I.AvailabilityEpisode))
        self.g.add((node, I.availabilityOfObject, self.obj))
        self.g.add((node, I.availableAt, place))
        self.g.add((node, I.availableDuring, self.interval(start, end, name=f"{name}Interval")))
        return node

    def point_event(self, kind, at, place, *, obj=None, name=None, robot=None):
        event = I[name or f"{kind}{self._counter}"]
        self.g.add((event, RDF.type, I.PickEvent if kind == "pick" else I.ReleaseEvent))
        self.g.add((event, I.hasActor, robot or self.robot))
        self.g.add((event, I.pickedObject if kind == "pick" else I.releasedObject, obj or self.obj))
        self.g.add((event, I.atTimepoint, at))
        self.g.add((event, I.occursAt, place))
        return event

    def move(self, start, end, *, origin=None, destination=None, name="move", robot=None):
        event = I[name]
        self.g.add((event, RDF.type, I.MoveEvent))
        self.g.add((event, I.hasActor, robot or self.robot))
        self.g.add((event, I.fromPlace, origin or self.origin))
        self.g.add((event, I.toPlace, destination or self.destination))
        self.g.add((event, I.duringInterval, self.interval(start, end, name=f"{name}Interval")))
        return event

    def standard_locations(self, *, include_destination=True):
        self.location(self.robot, self.origin, self.at(0, name="robotStart"), self.at(2.5, name="robotOriginEnd"), name="robotAtOrigin", robot=True)
        if include_destination:
            self.location(self.robot, self.destination, self.at(3, name="robotDestStart"), self.at(8, name="robotDestEnd"), name="robotAtDestination", robot=True)

    def valid_pick_move_release(self):
        self.standard_locations(include_destination=False)
        pick_time = self.at(1, name="pickTime")
        self.availability(self.origin, self.at(0, name="availableStart"), pick_time)
        self.point_event("pick", pick_time, self.origin, name="pick")
        self.move(self.at(2, name="moveStart"), self.at(3, name="moveEnd"))
        self.point_event("release", self.at(4, name="releaseTime"), self.destination, name="release")


class RobotBehaviorTests(unittest.TestCase):
    def codes(self, report):
        return {issue.code for issue in report.errors}

    def test_valid_pick_move_release_derives_consistent_state(self):
        s = Scenario()
        s.valid_pick_move_release()
        before = set(s.g)
        report = validate_robot_history(s.g)
        self.assertTrue(report.conforms, report.errors)
        self.assertEqual(set(s.g), before)
        holdings = [x for x in report.derived_facts if x.kind == "holding_episode"]
        self.assertEqual(len(holdings), 1)
        self.assertEqual(holdings[0].values[1].isoformat(), "2025-01-01T00:00:01+00:00")
        self.assertEqual(holdings[0].values[2].isoformat(), "2025-01-01T00:00:04+00:00")
        self.assertTrue(any(x.kind == "robot_location_transition" for x in report.derived_facts))
        self.assertTrue(any(x.kind == "availability_episode" for x in report.derived_facts))

    def test_release_without_preceding_pick_is_rejected(self):
        s = Scenario()
        s.standard_locations()
        s.point_event("release", s.at(2, name="releaseTime"), s.origin, name="release")
        report = validate_robot_history(s.g)
        self.assertIn("release_without_pick", self.codes(report))

    def test_repeated_pick_while_held_is_rejected(self):
        s = Scenario()
        s.standard_locations()
        pick_time = s.at(1, name="pick1Time")
        s.availability(s.origin, s.at(0, name="availStart"), pick_time)
        s.point_event("pick", pick_time, s.origin, name="pick1")
        s.point_event("pick", s.at(2, name="pick2Time"), s.origin, name="pick2")
        report = validate_robot_history(s.g)
        self.assertIn("repeated_pick", self.codes(report))

    def test_pick_at_wrong_place_is_rejected(self):
        s = Scenario()
        s.standard_locations()
        s.availability(s.origin, s.at(0, name="availStart"), s.at(4, name="availEnd"))
        s.point_event("pick", s.at(1, name="pickTime"), s.other, name="pick")
        report = validate_robot_history(s.g)
        self.assertIn("wrong_event_place", self.codes(report))
        self.assertIn("object_unavailable_at_pick", self.codes(report))

    def test_unavailable_object_cannot_be_picked(self):
        s = Scenario()
        s.standard_locations()
        s.availability(s.other, s.at(0, name="availStart"), s.at(4, name="availEnd"))
        s.point_event("pick", s.at(1, name="pickTime"), s.origin, name="pick")
        report = validate_robot_history(s.g)
        self.assertIn("object_unavailable_at_pick", self.codes(report))

    def test_incorrect_move_origin_is_rejected(self):
        s = Scenario()
        s.standard_locations()
        s.move(s.at(2, name="moveStart"), s.at(3, name="moveEnd"), origin=s.other)
        report = validate_robot_history(s.g)
        self.assertIn("wrong_move_origin", self.codes(report))

    def test_incorrect_move_destination_is_rejected(self):
        s = Scenario()
        s.location(s.robot, s.origin, s.at(0, name="locAStart"), s.at(2.5, name="locAEnd"), name="locA", robot=True)
        s.location(s.robot, s.other, s.at(3, name="locBStart"), s.at(8, name="locBEnd"), name="locB", robot=True)
        s.move(s.at(2, name="moveStart"), s.at(3, name="moveEnd"), destination=s.destination)
        report = validate_robot_history(s.g)
        self.assertIn("wrong_move_destination", self.codes(report))

    def test_held_object_is_reported_as_carried_with_robot(self):
        s = Scenario()
        s.valid_pick_move_release()
        report = validate_robot_history(s.g)
        carried = [fact for fact in report.derived_facts if fact.kind == "carried_during_move"]
        self.assertEqual(len(carried), 1)
        self.assertEqual(carried[0].subject, s.obj)
        self.assertEqual(carried[0].values[0], s.robot)

    def test_conflicting_robot_locations_are_rejected(self):
        s = Scenario()
        s.location(s.robot, s.origin, s.at(0, name="a0"), s.at(4, name="a4"), name="atA", robot=True)
        s.location(s.robot, s.other, s.at(2, name="b2"), s.at(5, name="b5"), name="atB", robot=True)
        report = validate_robot_history(s.g)
        self.assertIn("conflicting_locations", self.codes(report))

    def test_two_robots_cannot_hold_same_object_overlapping(self):
        s = Scenario()
        other_robot = I.robot2
        s.g.add((other_robot, RDF.type, I.Robot))
        start1, end1 = s.at(0, name="hold1Start"), s.at(4, name="hold1End")
        start2, end2 = s.at(2, name="hold2Start"), s.at(5, name="hold2End")
        for name, robot, start, end in (("hold1", s.robot, start1, end1), ("hold2", other_robot, start2, end2)):
            episode = I[name]
            s.g.add((episode, RDF.type, I.HoldingEpisode))
            s.g.add((episode, I.heldByRobot, robot))
            s.g.add((episode, I.heldObject, s.obj))
            s.g.add((episode, I.holdingDuring, s.interval(start, end, name=f"{name}Interval")))
        report = validate_robot_history(s.g)
        self.assertIn("multiple_holders", self.codes(report))

    def test_object_cannot_be_available_during_holding_episode(self):
        s = Scenario()
        start, end = s.at(0, name="holdingStart"), s.at(4, name="holdingEnd")
        holding = I.holding
        s.g.add((holding, RDF.type, I.HoldingEpisode))
        s.g.add((holding, I.heldByRobot, s.robot))
        s.g.add((holding, I.heldObject, s.obj))
        s.g.add((holding, I.holdingDuring, s.interval(start, end, name="holdingInterval")))
        s.availability(s.origin, s.at(2, name="availabilityStart"), s.at(5, name="availabilityEnd"))
        report = validate_robot_history(s.g)
        self.assertIn("available_while_held", self.codes(report))

    def test_simultaneous_actions_are_not_ordered_by_rdf_iteration(self):
        s = Scenario()
        s.standard_locations()
        s.availability(s.origin, s.at(0, name="availStart"), s.at(4, name="availEnd"))
        at = s.at(1, name="sameTime")
        s.point_event("pick", at, s.origin, name="pick")
        s.point_event("release", at, s.origin, name="release")
        report = validate_robot_history(s.g)
        self.assertIn("simultaneous_object_actions", {issue.code for issue in report.unknowns})
        self.assertFalse(any(x.kind == "holding_episode" for x in report.derived_facts))

    def test_pick_at_availability_end_uses_pre_event_state(self):
        s = Scenario()
        s.standard_locations()
        start, end = s.at(0, name="availStart"), s.at(2, name="availEnd")
        s.availability(s.origin, start, end)
        s.point_event("pick", s.at(2, name="pickAtAvailabilityEnd"), s.origin, name="pick")
        report = validate_robot_history(s.g)
        self.assertNotIn("object_unavailable_at_pick", self.codes(report))
        self.assertTrue(report.conforms, report.errors)

    def test_missing_time_and_location_are_reported_as_unknown(self):
        s = Scenario()
        s.availability(s.origin, s.at(0, name="availStart"), s.at(4, name="availEnd"))
        event = I.pickMissingTime
        s.g.add((event, RDF.type, I.PickEvent))
        s.g.add((event, I.hasActor, s.robot))
        s.g.add((event, I.pickedObject, s.obj))
        s.g.add((event, I.occursAt, s.origin))
        report = validate_robot_history(s.g)
        codes = {issue.code for issue in report.unknowns}
        self.assertIn("missing_value", codes)
        self.assertNotIn("location_unknown", self.codes(report))

    def test_missing_robot_location_is_insufficient_information(self):
        s = Scenario()
        s.availability(s.origin, s.at(0, name="availStart"), s.at(1, name="pickTime"))
        s.point_event("pick", I.pickTime, s.origin, name="pick")
        report = validate_robot_history(s.g)
        self.assertIn("location_unknown", {issue.code for issue in report.unknowns})
        self.assertFalse(any(x.kind == "holding_episode" for x in report.derived_facts))

    def test_absent_availability_history_is_unknown_not_unavailable(self):
        s = Scenario()
        s.standard_locations()
        s.point_event("pick", s.at(1, name="pickTime"), s.origin, name="pick")
        report = validate_robot_history(s.g)
        unknown_codes = {issue.code for issue in report.unknowns}
        self.assertIn("availability_unknown", unknown_codes)
        self.assertNotIn("object_unavailable_at_pick", self.codes(report))

    def test_missing_robot_type_is_unknown_under_open_world_semantics(self):
        s = Scenario()
        s.g.remove((s.robot, RDF.type, I.Robot))
        s.standard_locations()
        pick_time = s.at(1, name="pickTime")
        s.availability(s.origin, s.at(0, name="availStart"), pick_time)
        s.point_event("pick", pick_time, s.origin, name="pick")
        report = validate_robot_history(s.g)
        self.assertIn("required_type_unknown", {issue.code for issue in report.unknowns})
        self.assertFalse(report.errors)

    def test_simultaneous_conflicting_moves_are_reported_as_ambiguous(self):
        s = Scenario()
        s.standard_locations()
        start, end = s.at(2, name="sameMoveStart"), s.at(3, name="sameMoveEnd")
        s.move(start, end, origin=s.origin, destination=s.destination, name="move1")
        s.move(start, end, origin=s.origin, destination=s.other, name="move2")
        report = validate_robot_history(s.g)
        self.assertIn("simultaneous_moves_ambiguous", {issue.code for issue in report.unknowns})
        self.assertFalse(any(x.kind == "robot_location_transition" for x in report.derived_facts))

    def test_zero_length_interval_is_rejected(self):
        s = Scenario()
        same = s.at(1, name="sameInstant")
        s.availability(s.origin, same, same)
        report = validate_robot_history(s.g)
        self.assertIn("invalid_interval", self.codes(report))

    def test_offset_timestamp_is_normalized_to_utc(self):
        s = Scenario()
        point = s.at(0, name="offsetTime", timezone_text="+02:00")
        s.location(s.robot, s.origin, s.at(-8000, name="offsetLocStart"), s.at(-7000, name="offsetLocEnd"), name="offsetRobotAtOrigin", robot=True)
        s.availability(s.origin, s.at(-8000, name="offsetAvailStart"), s.at(-7000, name="offsetAvailEnd"))
        s.point_event("pick", point, s.origin, name="offsetPick")
        report = validate_robot_history(s.g)
        fact = next(x for x in report.derived_facts if x.kind == "holding_episode")
        self.assertEqual(fact.values[1].isoformat(), "2024-12-31T22:00:00+00:00")


if __name__ == "__main__":
    unittest.main()
