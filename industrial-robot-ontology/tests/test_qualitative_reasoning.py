from itertools import product
from pathlib import Path
import unittest

from rdflib import Graph, Namespace, RDF

from reasoning.allen import ALLEN, ALLEN_INVERSE, ALLEN_RELATIONS
from reasoning.network import QualitativeNetwork
from reasoning.rdf_io import (
    ALLEN_PROPERTY_IRIS,
    IRO,
    RCC8_PROPERTY_IRIS,
    load_qualitative_networks,
)
from reasoning.rcc8 import RCC8, RCC8_INVERSE, RCC8_RELATIONS


def reference_allen(start_a, end_a, start_b, end_b):
    """Independent reference classification by endpoint-order predicates."""
    if end_a < start_b:
        return "before"
    if start_a > end_b:
        return "after"
    if end_a == start_b:
        return "meets"
    if start_a == end_b:
        return "metBy"
    if start_a == start_b and end_a < end_b:
        return "starts"
    if start_a == start_b and end_a > end_b:
        return "startedBy"
    if start_a < start_b and end_a == end_b:
        return "finishedBy"
    if start_a > start_b and end_a == end_b:
        return "finishes"
    if start_a < start_b < end_a < end_b:
        return "overlaps"
    if start_b < start_a < end_b < end_a:
        return "overlappedBy"
    if start_a < start_b and end_b < end_a:
        return "contains"
    if start_b < start_a and end_a < end_b:
        return "during"
    if start_a == start_b and end_a == end_b:
        return "equalsInterval"
    raise AssertionError("No relation for valid intervals")


class CompositionTableTests(unittest.TestCase):
    def test_allen_169_cells_against_endpoint_orderings(self):
        reference = {(a, b): set() for a in ALLEN_RELATIONS for b in ALLEN_RELATIONS}
        # Six ranked endpoints enumerate every weak order type of three
        # nonempty intervals, including simultaneous endpoints.
        for points in product(range(6), repeat=6):
            a0, a1, b0, b1, c0, c1 = points
            if not (a0 < a1 and b0 < b1 and c0 < c1):
                continue
            ab = reference_allen(a0, a1, b0, b1)
            bc = reference_allen(b0, b1, c0, c1)
            ac = reference_allen(a0, a1, c0, c1)
            reference[(ab, bc)].add(ac)
        self.assertEqual(len(ALLEN.composition), 169)
        for pair, outcomes in reference.items():
            self.assertEqual(ALLEN.composition[pair], frozenset(outcomes), pair)

    def test_rcc8_all_cells_and_published_nontrivial_entries(self):
        self.assertEqual(len(RCC8.composition), 64)
        self.assertEqual(RCC8.composition[("DC", "DC")], frozenset(RCC8_RELATIONS))
        self.assertEqual(
            RCC8.composition[("TPP", "TPP")], frozenset({"TPP", "NTPP"})
        )
        self.assertEqual(
            RCC8.composition[("EC", "NTPP")], frozenset({"PO", "TPP", "NTPP"})
        )
        self.assertEqual(
            RCC8.composition[("TPPi", "TPP")], frozenset({"PO", "EQ", "TPP", "TPPi"})
        )
        for algebra in (ALLEN, RCC8):
            for (left, right), outcomes in algebra.composition.items():
                inverse_pair = (algebra.inverse[right], algebra.inverse[left])
                self.assertEqual(
                    algebra.composition[inverse_pair],
                    frozenset(algebra.inverse[outcome] for outcome in outcomes),
                )

    def test_inverse_maps_are_involutions(self):
        for relations, inverse in (
            (ALLEN_RELATIONS, ALLEN_INVERSE),
            (RCC8_RELATIONS, RCC8_INVERSE),
        ):
            self.assertEqual(set(relations), set(inverse))
            for relation in relations:
                self.assertEqual(inverse[inverse[relation]], relation)


class NetworkTests(unittest.TestCase):
    def test_self_equality_for_valid_network_entities(self):
        for algebra in (ALLEN, RCC8):
            network = QualitativeNetwork(algebra, ["valid"])
            self.assertEqual(network.candidates("valid", "valid"), {algebra.equality})

    def test_allen_before_transitivity_and_path_consistency(self):
        network = QualitativeNetwork(ALLEN)
        network.add_relation("a", "before", "b")
        network.add_relation("b", "before", "c")
        self.assertTrue(network.path_consistency())
        self.assertEqual(network.candidates("a", "c"), {"before"})

    def test_rcc8_disjunction_is_preserved(self):
        self.assertGreater(len(RCC8.composition[("DC", "DC")]), 1)
        network = QualitativeNetwork(RCC8)
        network.add_relation("a", "DC", "b")
        network.add_relation("b", "DC", "c")
        self.assertTrue(network.path_consistency())
        self.assertEqual(network.candidates("a", "c"), set(RCC8_RELATIONS))

    def test_contradictory_assertions_are_detected(self):
        network = QualitativeNetwork(ALLEN)
        network.add_relation("a", "before", "b")
        network.add_relation("a", "meets", "b")
        self.assertFalse(network.path_consistency())
        self.assertTrue(network.inconsistent)
        self.assertEqual(network.candidates("a", "b"), frozenset())

    def test_unknown_pair_remains_unconstrained(self):
        network = QualitativeNetwork(RCC8, ["a", "b"])
        self.assertEqual(network.candidates("a", "b"), frozenset(RCC8_RELATIONS))
        self.assertNotEqual(network.candidates("a", "b"), {"DC"})

    def test_path_consistency_propagates_across_three_entities(self):
        network = QualitativeNetwork(ALLEN)
        network.add_relation_set("a", {"before", "meets"}, "b")
        network.add_relation("b", "before", "c")
        self.assertTrue(network.path_consistency())
        self.assertEqual(network.candidates("a", "c"), {"before"})

    def test_rdf_loading_and_nonmutating_inferred_singletons(self):
        iro = Namespace(IRO)
        graph = Graph()
        a, b, c, irrelevant = (iro[name] for name in ("a", "b", "c", "irrelevant"))
        graph.add((a, RDF.type, iro.Interval))
        graph.add((c, RDF.type, iro.Interval))
        graph.add((a, ALLEN_PROPERTY_IRIS["before"], b))
        graph.add((b, ALLEN_PROPERTY_IRIS["before"], c))
        graph.add((iro.region1, RDF.type, iro.SpatialRegion))
        graph.add((iro.region1, RCC8_PROPERTY_IRIS["DC"], iro.region2))
        graph.add((irrelevant, RDF.type, iro.Robot))
        original = set(graph)

        networks = load_qualitative_networks(graph)
        self.assertTrue(networks.temporal.path_consistency())
        self.assertTrue(networks.spatial.path_consistency())
        self.assertEqual(networks.temporal.candidates(a, c), {"before"})
        self.assertIn((a, ALLEN_PROPERTY_IRIS["before"], c),
                      networks.temporal.inferred_triples(ALLEN_PROPERTY_IRIS))
        self.assertNotIn(irrelevant, networks.temporal.entities)
        self.assertNotIn(irrelevant, networks.spatial.entities)
        self.assertEqual(set(graph), original)


if __name__ == "__main__":
    unittest.main()
