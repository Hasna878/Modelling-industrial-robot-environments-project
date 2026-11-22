"""Generate docs/vocabulary.md from ontology annotations and example triples."""

from __future__ import annotations

from pathlib import Path

from rdflib import Graph, OWL, RDF, RDFS

from tools.vocabulary_coverage import IRO_NS, load_ontology_modules


ROOT = Path(__file__).resolve().parents[1]


def local(term: object) -> str:
    value = str(term)
    return value.split("#", 1)[-1] if "#" in value else value


def literal(graph: Graph, subject: object, predicate: object) -> str:
    values = list(graph.objects(subject, predicate))
    return str(values[0]) if values else "(not annotated)"


def main() -> None:
    ontology = load_ontology_modules()
    example = Graph().parse(ROOT / "data" / "example.ttl", format="turtle")
    classes = sorted((x for x in ontology.subjects(RDF.type, OWL.Class)
                      if str(x).startswith(IRO_NS)), key=str)
    properties = sorted((x for kind in (OWL.ObjectProperty, OWL.DatatypeProperty)
                         for x in ontology.subjects(RDF.type, kind)
                         if str(x).startswith(IRO_NS)), key=str)
    rows = [
        "# Vocabulary reference", "",
        "This reference is generated from the English `rdfs:label` and",
        "`rdfs:comment` annotations in all ten ontology modules. Each row includes",
        "an explicit assertion from `data/example.ttl`; it does not imply that the",
        "example triple is inferred or that the complete OWL semantics have been",
        "materialized.", "",
        f"**Inventory:** {len(classes)} classes, {len(properties)} properties.", "",
        "## Classes", "",
        "| Class | Parent classes | Meaning | Example individual |", "| --- | --- | --- | --- |",
    ]
    class_set = set(classes)
    for cls in classes:
        parents = [p for p in ontology.objects(cls, RDFS.subClassOf) if p in class_set]
        instance = next(iter(example.subjects(RDF.type, cls)), None)
        rows.append(f"| `{local(cls)}` | {', '.join(f'`{local(p)}`' for p in parents) or '—'} | {literal(ontology, cls, RDFS.comment)} | `{local(instance) if instance else '—'}` |")
    rows += ["", "## Object and datatype properties", "",
             "| Property | Domain | Range | Inverse | Characteristics | Meaning | Example assertion |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    characteristics = {
        OWL.FunctionalProperty: "functional",
        OWL.InverseFunctionalProperty: "inverse-functional",
        OWL.TransitiveProperty: "transitive",
        OWL.SymmetricProperty: "symmetric",
        OWL.AsymmetricProperty: "asymmetric",
        OWL.ReflexiveProperty: "reflexive",
        OWL.IrreflexiveProperty: "irreflexive",
    }
    for prop in properties:
        domains = [local(x) for x in ontology.objects(prop, RDFS.domain)]
        ranges = [local(x) for x in ontology.objects(prop, RDFS.range)]
        inverses = [local(x) for x in ontology.objects(prop, OWL.inverseOf)]
        chars = [name for kind, name in characteristics.items()
                 if (prop, RDF.type, kind) in ontology]
        triple = next(iter(example.triples((None, prop, None))), None)
        assertion = (f"`{local(triple[0])} {local(prop)} {local(triple[2])}`"
                     if triple else "—")
        rows.append(f"| `{local(prop)}` | {', '.join(f'`{x}`' for x in domains) or '—'} | {', '.join(f'`{x}`' for x in ranges) or '—'} | {', '.join(f'`{x}`' for x in inverses) or '—'} | {', '.join(chars) or '—'} | {literal(ontology, prop, RDFS.comment)} | {assertion} |")
    rows += ["", "## Reading the reference", "",
             "- Domain and range axioms describe OWL typing implications; they are",
             "  not closed-world validation constraints.",
             "- An inverse listed here is an OWL inverse axiom. The example graph",
             "  asserts inverse pairs explicitly where needed for its coverage check.",
             "- `owl:FunctionalProperty` does not mean that an RDF graph with two",
             "  values is syntactically rejected; SHACL/Python perform closed-world",
             "  validation where required.",
             "- Allen/RCC8 composition and relation-network consistency are",
             "  implemented by Python, not by these OWL property declarations.", ""]
    (ROOT / "docs" / "vocabulary.md").write_text("\n".join(rows), encoding="utf-8")
    print(f"Wrote docs/vocabulary.md for {len(classes)} classes and {len(properties)} properties")


if __name__ == "__main__":
    main()
