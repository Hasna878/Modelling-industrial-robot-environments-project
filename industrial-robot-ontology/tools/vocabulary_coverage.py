"""Explicit instance and property coverage for the ten ontology modules."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from rdflib import Graph, OWL, RDF


ROOT = Path(__file__).resolve().parents[1]
IRO_NS = "https://example.org/industrial-robot-ontology#"


@dataclass(frozen=True)
class CoverageReport:
    classes: frozenset[str]
    properties: frozenset[str]
    missing_classes: tuple[str, ...]
    missing_properties: tuple[str, ...]

    @property
    def conforms(self) -> bool:
        return not self.missing_classes and not self.missing_properties


def load_ontology_modules(directory: Path | None = None) -> Graph:
    """Parse all ontology Turtle modules into one vocabulary graph."""
    module_dir = directory or ROOT / "ontology"
    graph = Graph()
    for path in sorted(module_dir.glob("*.ttl")):
        graph.parse(path, format="turtle")
    return graph


def check_coverage(ontology: Graph, example: Graph) -> CoverageReport:
    """Compare defined IRO classes/properties with explicit example triples.

    Only direct ``rdf:type`` assertions and predicate occurrences in the input
    graph count. The function does not apply RDF, RDFS, OWL, or SHACL inference.
    Standard RDF/RDFS/OWL/SHACL terms are excluded by the IRO namespace filter.
    """
    classes = {
        term for term in ontology.subjects(RDF.type, OWL.Class)
        if str(term).startswith(IRO_NS)
    }
    properties = {
        term for term in ontology.subjects(RDF.type, OWL.ObjectProperty)
        if str(term).startswith(IRO_NS)
    }
    properties.update(
        term for term in ontology.subjects(RDF.type, OWL.DatatypeProperty)
        if str(term).startswith(IRO_NS)
    )
    typed = {cls for _, _, cls in example.triples((None, RDF.type, None))}
    used = {predicate for _, predicate, _ in example}
    names = lambda terms: tuple(sorted(str(term) for term in terms))
    return CoverageReport(
        frozenset(names(classes)),
        frozenset(names(properties)),
        names(classes - typed),
        names(properties - used),
    )


def main() -> int:
    ontology = load_ontology_modules()
    example = Graph().parse(ROOT / "data" / "example.ttl", format="turtle")
    report = check_coverage(ontology, example)
    print(f"Defined classes: {len(report.classes)}; explicitly instantiated: {len(report.classes) - len(report.missing_classes)}")
    print(f"Defined properties: {len(report.properties)}; explicitly used: {len(report.properties) - len(report.missing_properties)}")
    print("Missing classes:", list(report.missing_classes))
    print("Missing properties:", list(report.missing_properties))
    return 0 if report.conforms else 1


if __name__ == "__main__":
    raise SystemExit(main())
