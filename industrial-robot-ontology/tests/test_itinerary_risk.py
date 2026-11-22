import unittest
from datetime import datetime, timedelta, timezone

from rdflib import Graph, Literal, Namespace, RDF
from rdflib.namespace import XSD

from reasoning.itinerary_risk import TIME_STAMP, analyze_itinerary_overlaps


I = Namespace("https://example.org/industrial-robot-ontology#")
BASE = datetime(2025, 1, 1, tzinfo=timezone.utc)


class ItineraryGraph:
    def __init__(self):
        self.graph = Graph()

    def point(self, name, second):
        node = I[name]
        self.graph.add((node, RDF.type, I.Timepoint))
        lexical = (BASE + timedelta(seconds=second)).isoformat().replace("+00:00", "Z")
        self.graph.add((node, TIME_STAMP, Literal(lexical, datatype=XSD.dateTime)))
        return node

    def interval(self, name, start, end, *, concrete=True):
        node = I[name]
        self.graph.add((node, RDF.type, I.Interval))
        if concrete:
            self.graph.add((node, I.hasBeginning, self.point(f"{name}Begin", start)))
            self.graph.add((node, I.hasEnd, self.point(f"{name}End", end)))
        return node

    def route(self, label, robot_name, spans, *, regions=None, concrete=True):
        robot, itinerary = I[robot_name], I[f"itinerary{label}"]
        self.graph.add((robot, RDF.type, I.Robot))
        self.graph.add((itinerary, RDF.type, I.Itinerary))
        self.graph.add((itinerary, I.followedBy, robot))
        steps = []
        for index, (start, end) in enumerate(spans, 1):
            step = I[f"step{label}{index}"]
            place = I[f"place{label}{index}"]
            interval = self.interval(f"interval{label}{index}", start, end, concrete=concrete)
            segment = I[f"segment{label}{index}"]
            self.graph.add((step, RDF.type, I.ItineraryStep))
            self.graph.add((place, RDF.type, I.Place))
            self.graph.add((step, I.stepOf, itinerary))
            self.graph.add((itinerary, I.hasStep, step))
            self.graph.add((step, I.stepAtPlace, place))
            self.graph.add((step, I.stepDuring, interval))
            self.graph.add((step, I.stepHasSegment, segment))
            self.graph.add((segment, RDF.type, I.RouteSegment))
            if regions:
                region = regions[index - 1]
                self.graph.add((region, RDF.type, I.SpatialRegion))
                self.graph.add((segment, I.segmentRegion, region))
            steps.append(step)
        for before, after in zip(steps, steps[1:]):
            self.graph.add((before, I.nextStep, after))
        return itinerary, robot, steps

    def move_for(self, itinerary, robot, start, end, name="move"):
        move = I[name]
        origin, destination = I[f"{name}Origin"], I[f"{name}Destination"]
        self.graph.add((move, RDF.type, I.MoveEvent))
        self.graph.add((move, I.hasActor, robot))
        self.graph.add((robot, RDF.type, I.Agent))
        self.graph.add((origin, RDF.type, I.Place))
        self.graph.add((destination, RDF.type, I.Place))
        self.graph.add((move, I.fromPlace, origin))
        self.graph.add((move, I.toPlace, destination))
        self.graph.add((move, I.occursAt, destination))
        self.graph.add((move, I.duringInterval, self.interval(f"{name}Interval", start, end)))
        self.graph.add((itinerary, I.forMove, move))
        return move

    def connect(self, relation, region_a, region_b):
        self.graph.add((region_a, I[relation], region_b))


class ItineraryRiskTests(unittest.TestCase):
    def compare_two(self, *, span_a=(0, 3), span_b=(1, 4), relation=None, regions=True):
        data = ItineraryGraph()
        r1 = I.r1 if regions else None
        r2 = I.r2 if regions else None
        a, _, _ = data.route("A", "robotA", [span_a], regions=[r1] if r1 else None)
        b, _, _ = data.route("B", "robotB", [span_b], regions=[r2] if r2 else None)
        if relation:
            data.connect(relation, r1, r2)
        return data, analyze_itinerary_overlaps(data.graph)

    def test_spatial_overlap_without_temporal_overlap_is_no_risk(self):
        _, report = self.compare_two(span_a=(0, 1), span_b=(2, 3), relation="PO")
        self.assertEqual(report.assessments[0].classification, "no_risk")
        self.assertEqual(report.assessments[0].temporal_relations, {"before"})

    def test_meeting_intervals_have_no_positive_duration_overlap(self):
        _, report = self.compare_two(span_a=(0, 1), span_b=(1, 2), relation="PO")
        self.assertEqual(report.assessments[0].temporal_relations, {"meets"})
        self.assertEqual(report.assessments[0].classification, "no_risk")

    def test_temporal_overlap_without_spatial_overlap_is_no_risk(self):
        _, report = self.compare_two(relation="DC")
        self.assertEqual(report.assessments[0].classification, "no_risk")
        self.assertEqual(report.assessments[0].spatial_relations, {"DC"})

    def test_spatial_and_temporal_overlap_reports_potential_risk(self):
        data, report = self.compare_two(relation="PO")
        self.assertEqual(report.assessments[0].classification, "confirmed_potential_collision_risk")
        explicit = set(data.graph)
        analyze_itinerary_overlaps(data.graph)
        self.assertEqual(set(data.graph), explicit)

    def test_ec_boundary_contact_is_separate(self):
        _, report = self.compare_two(relation="EC")
        self.assertEqual(report.assessments[0].classification, "boundary_contact")

    def test_dc_is_spatial_separation(self):
        _, report = self.compare_two(relation="DC")
        self.assertEqual(report.assessments[0].classification, "no_risk")

    def test_unknown_spatial_relationship_remains_a_candidate_set(self):
        _, report = self.compare_two(relation=None)
        assessment = report.assessments[0]
        self.assertEqual(assessment.spatial_relations, frozenset({"DC", "EC", "PO", "EQ", "TPP", "TPPi", "NTPP", "NTPPi"}))
        self.assertEqual(assessment.classification, "possible_potential_collision_risk")

    def test_unknown_temporal_relationship_can_still_be_possible(self):
        data = ItineraryGraph()
        a, _, _ = data.route("A", "robotA", [(0, 1)], regions=[I.r1], concrete=False)
        b, _, _ = data.route("B", "robotB", [(1, 2)], regions=[I.r2], concrete=False)
        data.connect("PO", I.r1, I.r2)
        report = analyze_itinerary_overlaps(data.graph)
        assessment = report.assessments[0]
        self.assertEqual(assessment.temporal_relations, frozenset({
            "before", "after", "meets", "metBy", "overlaps", "overlappedBy",
            "starts", "startedBy", "during", "contains", "finishes", "finishedBy", "equalsInterval",
        }))
        self.assertEqual(assessment.classification, "possible_potential_collision_risk")

    def test_rcc8_path_consistency_preserves_disjunctive_result(self):
        data = ItineraryGraph()
        data.route("A", "robotA", [(0, 3)], regions=[I.r1])
        data.route("B", "robotB", [(1, 4)], regions=[I.r3])
        data.connect("TPP", I.r1, I.r2)
        data.connect("TPP", I.r2, I.r3)
        report = analyze_itinerary_overlaps(data.graph)
        self.assertEqual(report.assessments[0].spatial_relations, {"TPP", "NTPP"})
        self.assertEqual(report.assessments[0].classification, "confirmed_potential_collision_risk")

    def test_different_robots_on_different_itineraries_are_compared(self):
        _, report = self.compare_two(relation="PO")
        result = report.assessments[0]
        self.assertNotEqual(result.robot_a, result.robot_b)
        self.assertNotEqual(result.itinerary_a, result.itinerary_b)

    def test_same_robot_itineraries_are_excluded(self):
        data = ItineraryGraph()
        data.route("A", "sameRobot", [(0, 3)], regions=[I.r1])
        data.route("B", "sameRobot", [(1, 4)], regions=[I.r2])
        data.connect("PO", I.r1, I.r2)
        report = analyze_itinerary_overlaps(data.graph)
        self.assertEqual(report.assessments, [])
        self.assertEqual(len(report.excluded_same_robot), 1)

    def test_itinerary_cycle_fails_shacl_before_comparison(self):
        data = ItineraryGraph()
        itinerary, _, steps = data.route("A", "robotA", [(0, 1), (1, 2)], regions=[I.r1, I.r2])
        data.graph.add((steps[1], I.nextStep, steps[0]))
        data.route("B", "robotB", [(0, 2)], regions=[I.r3])
        report = analyze_itinerary_overlaps(data.graph)
        self.assertFalse(report.shacl_conforms)
        self.assertTrue(any(issue.code == "shacl_violation" for issue in report.errors))
        self.assertEqual(report.assessments, [])

    def test_disconnected_itinerary_steps_fail_shacl_before_comparison(self):
        data = ItineraryGraph()
        _, _, steps = data.route("A", "robotA", [(0, 1), (1, 2)], regions=[I.r1, I.r2])
        data.graph.remove((steps[0], I.nextStep, steps[1]))
        data.route("B", "robotB", [(0, 2)], regions=[I.r3])
        report = analyze_itinerary_overlaps(data.graph)
        self.assertFalse(report.shacl_conforms)
        self.assertEqual(report.assessments, [])

    def test_step_outside_associated_move_interval_is_rejected(self):
        data = ItineraryGraph()
        itinerary, robot, _ = data.route("A", "robotA", [(-1, 2)], regions=[I.r1])
        data.move_for(itinerary, robot, 0, 1)
        report = analyze_itinerary_overlaps(data.graph)
        self.assertTrue(any(issue.code == "step_outside_move" for issue in report.errors))
        self.assertEqual(report.assessments, [])

    def test_associated_move_actor_must_match_itinerary_robot(self):
        data = ItineraryGraph()
        itinerary, _, _ = data.route("A", "robotA", [(0, 1)], regions=[I.r1])
        other = I.otherRobot
        data.graph.add((other, RDF.type, I.Robot))
        data.move_for(itinerary, other, 0, 1)
        report = analyze_itinerary_overlaps(data.graph)
        self.assertTrue(any(issue.code == "move_robot_mismatch" for issue in report.errors))

    def test_multiple_steps_compare_pairwise_with_one_shared_segment(self):
        data = ItineraryGraph()
        data.route("A", "robotA", [(0, 1), (1, 2)], regions=[I.r1, I.r3])
        data.route("B", "robotB", [(0, 2)], regions=[I.r2])
        data.connect("PO", I.r1, I.r2)
        data.connect("DC", I.r3, I.r2)
        report = analyze_itinerary_overlaps(data.graph)
        self.assertEqual(len(report.assessments), 2)
        classes = {x.classification for x in report.assessments}
        self.assertEqual(classes, {"confirmed_potential_collision_risk", "no_risk"})
        shared = [x for x in report.assessments if x.classification == "confirmed_potential_collision_risk"]
        self.assertEqual(len(shared), 1)


if __name__ == "__main__":
    unittest.main()
