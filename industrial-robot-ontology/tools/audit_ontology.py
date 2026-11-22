"""Parse and run repeatable structural checks over local OWL/Turtle modules.

This is not a formal OWL 2 DL profile checker. It verifies module metadata,
annotations, property signatures, local imports, and simple-property usage
patterns that occur in this project.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from rdflib import Graph, OWL, RDF, RDFS

from tools.vocabulary_coverage import IRO_NS


ROOT = Path(__file__).resolve().parents[1]
ONTOLOGY_DIR = ROOT / "ontology"


def audit() -> list[str]:
    errors: list[str] = []
    graph = Graph()
    module_by_iri = {}
    paths = sorted(ONTOLOGY_DIR.glob("*.ttl"))
    for path in paths:
        before = set(graph.subjects(RDF.type, OWL.Ontology))
        temporary = Graph().parse(path, format="turtle")
        for triple in temporary:
            graph.add(triple)
        ontology_nodes = set(temporary.subjects(RDF.type, OWL.Ontology))
        if len(ontology_nodes) != 1:
            errors.append(f"{path.name}: expected exactly one owl:Ontology node")
        else:
            module_by_iri[next(iter(ontology_nodes))] = path

    classes = {x for x in graph.subjects(RDF.type, OWL.Class) if str(x).startswith(IRO_NS)}
    object_properties = {x for x in graph.subjects(RDF.type, OWL.ObjectProperty) if str(x).startswith(IRO_NS)}
    data_properties = {x for x in graph.subjects(RDF.type, OWL.DatatypeProperty) if str(x).startswith(IRO_NS)}
    entities = classes | object_properties | data_properties
    for entity in sorted(entities, key=str):
        for annotation, name in ((RDFS.label, "English label"), (RDFS.comment, "English comment")):
            if not any(getattr(value, "language", None) == "en"
                       for value in graph.objects(entity, annotation)):
                errors.append(f"{entity}: missing {name}")

    for prop in sorted(object_properties | data_properties, key=str):
        domains, ranges = set(graph.objects(prop, RDFS.domain)), set(graph.objects(prop, RDFS.range))
        if len(domains) != 1:
            errors.append(f"{prop}: expected one declared domain, found {len(domains)}")
        if len(ranges) != 1:
            errors.append(f"{prop}: expected one declared range, found {len(ranges)}")
        for inverse in graph.objects(prop, OWL.inverseOf):
            inverse_domains = set(graph.objects(inverse, RDFS.domain))
            inverse_ranges = set(graph.objects(inverse, RDFS.range))
            if ranges and inverse_domains and ranges != inverse_domains:
                errors.append(f"{prop}: range does not match inverse domain {inverse}")
            if domains and inverse_ranges and domains != inverse_ranges:
                errors.append(f"{prop}: domain does not match inverse range {inverse}")

    # Resolve each local owl:imports IRI against the ontology IRI declared by
    # one of the ten files, then check that the resulting module graph is DAG.
    adjacency = defaultdict(set)
    for module, path in module_by_iri.items():
        for imported in graph.objects(module, OWL.imports):
            if imported not in module_by_iri:
                errors.append(f"{path.name}: unresolved local import {imported}")
            else:
                adjacency[module].add(imported)
    visiting: set[object] = set()
    visited: set[object] = set()

    def visit(node: object) -> None:
        if node in visiting:
            errors.append(f"cyclic ontology import includes {node}")
            return
        if node in visited:
            return
        visiting.add(node)
        for child in adjacency[node]:
            visit(child)
        visiting.remove(node)
        visited.add(node)

    for module in module_by_iri:
        visit(module)

    # A transitive role and its superproperties/inverses are non-simple. Check
    # OWL constructs that require simple object properties in OWL 2 DL.
    transitive = set(graph.subjects(RDF.type, OWL.TransitiveProperty))
    non_simple = set(transitive)
    changed = True
    while changed:
        changed = False
        for prop in tuple(non_simple):
            inverse = graph.value(prop, OWL.inverseOf)
            if inverse is not None and inverse not in non_simple:
                non_simple.add(inverse)
                changed = True
            for parent in graph.objects(prop, RDFS.subPropertyOf):
                if parent not in non_simple:
                    non_simple.add(parent)
                    changed = True
        for prop in tuple(non_simple):
            for inverse in graph.subjects(OWL.inverseOf, prop):
                if inverse not in non_simple:
                    non_simple.add(inverse)
                    changed = True
            for child in graph.subjects(RDFS.subPropertyOf, prop):
                if child in transitive and child not in non_simple:
                    non_simple.add(child)
                    changed = True

    restricted_cardinality = (OWL.cardinality, OWL.minCardinality, OWL.maxCardinality,
                              OWL.qualifiedCardinality, OWL.minQualifiedCardinality,
                              OWL.maxQualifiedCardinality, OWL.hasSelf)
    for restriction in graph.subjects(RDF.type, OWL.Restriction):
        properties = set(graph.objects(restriction, OWL.onProperty))
        if any(graph.value(restriction, characteristic) is not None
               for characteristic in restricted_cardinality):
            for prop in properties & non_simple:
                errors.append(f"restriction {restriction} uses non-simple transitive property {prop}")

    simple_only_characteristics = {
        OWL.FunctionalProperty, OWL.InverseFunctionalProperty,
        OWL.AsymmetricProperty, OWL.IrreflexiveProperty,
    }
    for characteristic in simple_only_characteristics:
        for prop in graph.subjects(RDF.type, characteristic):
            if prop in non_simple:
                errors.append(f"{prop}: {characteristic.split('#')[-1]} is used on a non-simple property")

    for left, right in graph.subject_objects(OWL.propertyDisjointWith):
        if left in non_simple or right in non_simple:
            errors.append(f"disjoint-property axiom uses a non-simple property: {left}, {right}")

    print(f"Parsed ontology modules: {len(paths)}")
    print(f"IRO classes: {len(classes)}; object properties: {len(object_properties)}; datatype properties: {len(data_properties)}")
    print(f"Declared transitive object properties: {len(transitive)}; non-simple role expressions: {len(non_simple)}")
    return errors


if __name__ == "__main__":
    problems = audit()
    if problems:
        print("Audit findings:")
        for problem in problems:
            print(f"- {problem}")
        raise SystemExit(1)
    print("Structural checks passed (this is not an OWL 2 DL reasoner/profile proof).")
