"""End-to-end checks for the static example and its six SPARQL questions."""

from __future__ import annotations

import unittest
from pathlib import Path

from pyshacl import validate
from rdflib import Graph, Namespace, OWL, RDF
from rdflib.namespace import XSD

from queries.run_queries import load_example, run_q3_with_reasoning, run_query
from reasoning.itinerary_risk import analyze_itinerary_overlaps
from reasoning.rdf_io import load_qualitative_networks
from reasoning.robot_behavior import TIME_STAMP, validate_robot_history
from tools.vocabulary_coverage import check_coverage


ROOT = Path(__file__).resolve().parents[1]
IRO = Namespace("https://example.org/industrial-robot-ontology#")
TIME = Namespace("http://www.w3.org/2006/time#")


def ontology_graph() -> Graph:
    graph = Graph()
    for path in sorted((ROOT / "ontology").glob("*.ttl")):
        graph.parse(path, format="turtle")
    return graph


def shapes_graph() -> Graph:
    graph = Graph()
    for path in sorted((ROOT / "shacl").glob("*.ttl")):
        graph.parse(path, format="turtle")
    return graph


class ExampleIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = load_example()
        cls.ontology = ontology_graph()

    def test_example_conforms_to_all_shacl_modules(self) -> None:
        conforms, _, report = validate(
            self.data, shacl_graph=shapes_graph(), inference="none", advanced=True
        )
        self.assertTrue(conforms, report)

    def test_robot_history_has_no_errors_or_unknowns(self) -> None:
        report = validate_robot_history(self.data)
        self.assertEqual(report.errors, [])
        self.assertEqual(report.unknowns, [])
        self.assertGreaterEqual(len(report.derived_facts), 1)

    def test_every_ontology_class_has_an_explicit_instance(self) -> None:
        report = check_coverage(self.ontology, self.data)
        self.assertEqual(report.missing_classes, ())
        self.assertEqual(len(report.classes), 28)

    def test_every_ontology_property_is_used_by_an_asserted_triple(self) -> None:
        report = check_coverage(self.ontology, self.data)
        self.assertEqual(report.missing_properties, ())
        self.assertEqual(len(report.properties), 81)

    def test_allen_and_rcc8_networks_are_consistent(self) -> None:
        networks = load_qualitative_networks(self.data)
        self.assertTrue(networks.temporal.path_consistency())
        self.assertTrue(networks.spatial.path_consistency())

    def test_itinerary_analysis_reports_the_shared_corridor_risk(self) -> None:
        report = analyze_itinerary_overlaps(self.data, shacl_graph=shapes_graph())
        self.assertTrue(report.shacl_conforms)
        self.assertTrue(report.temporal_network_consistent)
        self.assertTrue(report.spatial_network_consistent)
        expected = [
            assessment for assessment in report.assessments
            if assessment.step_a == IRO.stepA2 and assessment.step_b == IRO.stepB2
        ]
        self.assertEqual(len(expected), 1)
        self.assertEqual(expected[0].classification, "confirmed_potential_collision_risk")
        self.assertEqual(expected[0].spatial_relations, frozenset({"PO"}))
        self.assertEqual(expected[0].temporal_relations, frozenset({"equalsInterval"}))

    def test_q1_available_tools_expected_value(self) -> None:
        rows = run_query(self.data, "Q1")
        self.assertEqual([row["tool"] for row in rows], [IRO.clampTool])

    def test_q2_robot_location_expected_value(self) -> None:
        rows = run_query(self.data, "Q2")
        self.assertEqual([row["place"] for row in rows], [IRO.sharedCorridor])

    def test_q3_returns_point_and_interval_events_strictly_before_move(self) -> None:
        rows = run_query(self.data, "Q3")
        self.assertEqual({row["event"] for row in rows},
                         {IRO.inspectionAction, IRO.inspectionEvent})

    def test_q3_wrapper_adds_before_relations_inferred_by_allen_path_consistency(self) -> None:
        graph = Graph()
        for triple in self.data:
            graph.add(triple)
        graph.remove((IRO.inspectionInterval, IRO.before, IRO.moveAInterval))
        inferred_interval = IRO.qualitativeOnlyInterval
        bridge = IRO.qualitativeBridgeInterval
        graph.add((inferred_interval, RDF.type, IRO.Interval))
        graph.add((bridge, RDF.type, IRO.Interval))
        graph.add((IRO.qualitativeOnlyEvent, RDF.type, IRO.Event))
        graph.add((IRO.qualitativeOnlyEvent, IRO.hasParticipant, IRO.robotA))
        graph.add((IRO.qualitativeOnlyEvent, IRO.duringInterval, inferred_interval))
        graph.add((inferred_interval, IRO.before, bridge))
        graph.add((bridge, IRO.before, IRO.moveAInterval))
        self.assertNotIn(IRO.qualitativeOnlyEvent,
                         {row["event"] for row in run_query(graph, "Q3")})
        results = {row["event"] for row in run_q3_with_reasoning(graph)}
        self.assertIn(IRO.qualitativeOnlyEvent, results)

    def test_q4_returns_places_in_route_order(self) -> None:
        rows = run_query(self.data, "Q4")
        self.assertEqual([row["place"] for row in rows],
                         [IRO.warehouse, IRO.sharedCorridor, IRO.packagingCell])
        self.assertEqual([row["step"] for row in rows],
                         [IRO.stepA1, IRO.stepA2, IRO.stepA3])

    def test_q5_returns_machine_with_requested_function(self) -> None:
        rows = run_query(self.data, "Q5")
        self.assertEqual([row["machine"] for row in rows], [IRO.robotA])

    def test_q6_returns_distinct_colocated_robots_and_overlap(self) -> None:
        rows = run_query(self.data, "Q6")
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual((row["robotA"], row["robotB"], row["place"]),
                         (IRO.robotA, IRO.robotB, IRO.sharedCorridor))
        self.assertEqual(str(row["startA"]), "2025-04-15T10:02:00Z")
        self.assertEqual(str(row["endA"]), "2025-04-15T10:04:00Z")

    def test_query_time_is_timezone_qualified_and_half_open(self) -> None:
        timestamps = list(self.data.objects(None, TIME.inXSDDateTimeStamp))
        self.assertTrue(timestamps)
        self.assertTrue(all(value.datatype == XSD.dateTimeStamp for value in timestamps))
        self.assertTrue(all("Z" in str(value) or "+" in str(value) for value in timestamps))
        for name in ("q1_available_tools.rq", "q2_robot_location.rq"):
            query = (ROOT / "queries" / name).read_text(encoding="utf-8")
            self.assertIn("^^xsd:dateTimeStamp", query)
        query_path = ROOT / "queries" / "q2_robot_location.rq"
        source = query_path.read_text(encoding="utf-8")
        at_boundary = source.replace("10:03:00Z", "10:04:00Z")
        rows = [dict(row.asdict()) for row in self.data.query(at_boundary)]
        self.assertEqual(rows, [])

    def test_timezone_predicate_matches_existing_reasoner_configuration(self) -> None:
        self.assertEqual(TIME.inXSDDateTimeStamp, TIME_STAMP)


if __name__ == "__main__":
    unittest.main(verbosity=2)
