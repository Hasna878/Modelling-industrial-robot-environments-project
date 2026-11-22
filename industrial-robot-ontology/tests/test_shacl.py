from pathlib import Path
import unittest

from pyshacl import validate
from rdflib import Graph


ROOT = Path(__file__).resolve().parents[1]
SHAPES_DIR = ROOT / "shacl"
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def load_shapes() -> Graph:
    graph = Graph()
    for path in sorted(SHAPES_DIR.glob("*-shapes.ttl")):
        graph.parse(path, format="turtle")
    return graph


def conforms(fixture_name: str) -> tuple[bool, str]:
    data_graph = Graph().parse(FIXTURES_DIR / fixture_name, format="turtle")
    is_conformant, _, report_text = validate(
        data_graph,
        shacl_graph=load_shapes(),
        inference="none",
        advanced=True,
    )
    return is_conformant, report_text


class ShaclValidationTests(unittest.TestCase):
    def assert_fixture(self, fixture_name: str, expected: bool) -> None:
        actual, report = conforms(fixture_name)
        self.assertEqual(actual, expected, f"{fixture_name}:\n{report}")

    def test_valid_machine_connection(self) -> None:
        self.assert_fixture("connection-valid.ttl", True)

    def test_valid_machine_connection_with_reversed_endpoints(self) -> None:
        self.assert_fixture("connection-valid-reversed.ttl", True)

    def test_missing_connection_endpoint_fails(self) -> None:
        self.assert_fixture("connection-missing-endpoint.ttl", False)

    def test_invalid_downstream_connection_fails(self) -> None:
        self.assert_fixture("downstream-invalid.ttl", False)

    def test_valid_robot_location_and_object_state(self) -> None:
        self.assert_fixture("robot-location-valid.ttl", True)

    def test_missing_robot_location_field_fails(self) -> None:
        self.assert_fixture("robot-location-missing-field.ttl", False)

    def test_event_and_trigger_consistency(self) -> None:
        self.assert_fixture("events-valid.ttl", True)

    def test_inconsistent_function_trigger_fails(self) -> None:
        self.assert_fixture("events-invalid-function-trigger.ttl", False)

    def test_valid_multistep_itinerary(self) -> None:
        self.assert_fixture("itinerary-valid-multistep.ttl", True)

    def test_valid_one_step_itinerary(self) -> None:
        self.assert_fixture("itinerary-valid-one-step.ttl", True)

    def test_empty_itinerary_fails(self) -> None:
        self.assert_fixture("itinerary-empty.ttl", False)

    def test_itinerary_cycle_fails(self) -> None:
        self.assert_fixture("itinerary-cycle.ttl", False)

    def test_disconnected_itinerary_step_fails(self) -> None:
        self.assert_fixture("itinerary-disconnected.ttl", False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
