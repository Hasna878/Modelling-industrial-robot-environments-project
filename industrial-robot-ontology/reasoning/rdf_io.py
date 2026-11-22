"""RDFLib adapters for Allen and RCC8 qualitative networks."""

from dataclasses import dataclass

from rdflib import Graph, RDF, URIRef

from .allen import ALLEN, ALLEN_RELATIONS
from .network import QualitativeNetwork
from .rcc8 import RCC8, RCC8_RELATIONS

IRO = "https://example.org/industrial-robot-ontology#"
INTERVAL_CLASS = URIRef(IRO + "Interval")
SPATIAL_REGION_CLASS = URIRef(IRO + "SpatialRegion")
ALLEN_PROPERTY_IRIS = {name: URIRef(IRO + name) for name in ALLEN_RELATIONS}
RCC8_PROPERTY_IRIS = {name: URIRef(IRO + name) for name in RCC8_RELATIONS}
ALLEN_IRI_TO_RELATION = {iri: name for name, iri in ALLEN_PROPERTY_IRIS.items()}
RCC8_IRI_TO_RELATION = {iri: name for name, iri in RCC8_PROPERTY_IRIS.items()}


@dataclass(frozen=True)
class QualitativeNetworks:
    temporal: QualitativeNetwork
    spatial: QualitativeNetwork


def _explicitly_typed(graph: Graph, class_iri: URIRef) -> set[object]:
    return {subject for subject in graph.subjects(RDF.type, class_iri)}


def _load_one(
    graph: Graph,
    algebra,
    class_iri: URIRef,
    property_map: dict[str, URIRef],
) -> QualitativeNetwork:
    # Explicit type assertions seed isolated entities. Relation endpoints are
    # also included because the relation predicate explicitly places them in
    # that calculus; unrelated graph individuals are never added.
    entities = _explicitly_typed(graph, class_iri)
    assertions: list[tuple[object, str, object]] = []
    for relation, property_iri in property_map.items():
        for left, right in graph.subject_objects(property_iri):
            if not hasattr(right, "n3"):
                raise ValueError(f"Relation {relation} must connect RDF resources, not literals")
            entities.add(left)
            entities.add(right)
            assertions.append((left, relation, right))

    network = QualitativeNetwork(algebra, entities)
    for left, relation, right in assertions:
        network.add_relation(left, relation, right)
    return network


def load_qualitative_networks(graph: Graph) -> QualitativeNetworks:
    """Load separate networks from asserted relation triples in an RDF graph.

    The function reads only predicates in the Allen/RCC8 property maps. It does
    not mutate the graph, follow owl:imports, or classify all graph individuals
    as intervals or regions.
    """
    temporal = _load_one(graph, ALLEN, INTERVAL_CLASS, ALLEN_PROPERTY_IRIS)
    spatial = _load_one(graph, RCC8, SPATIAL_REGION_CLASS, RCC8_PROPERTY_IRIS)
    return QualitativeNetworks(temporal=temporal, spatial=spatial)
