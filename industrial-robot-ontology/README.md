# Modelling Industrial Robot Environments

This repository is a modular OWL/RDF knowledge model for industrial
environments containing machines, connections, functions, robots, places,
events, and itineraries. It includes Turtle ontology modules, SHACL validation,
Python qualitative and event-history reasoning, a sample RDF graph, six SPARQL
competency queries, and automated tests.

The original homework asks for a formal specification with axioms, separated
modules, documentation, example data covering all classes and properties, and
answers to six competency questions. The project follows that scope. The
machine line and robot scenario in the sample are illustrative rather than a
survey of an entire factory.

## Quick start on Windows PowerShell

From the project directory, create a local environment and install the declared
dependencies:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Generate the example graph, check that it explicitly covers every ontology
class and property, run the six questions, and run the complete test suite:

```powershell
python tools\build_example.py
python tools\vocabulary_coverage.py
python -m tools.audit_ontology
python -m tools.render_vocabulary_reference
python queries\run_queries.py
python -m unittest discover -s tests -v
```

The coverage report should show 28/28 classes and 81/81 properties. The test
suite includes RDFLib parsing, PySHACL validation, robot history checks,
qualitative network checks, itinerary risk checks, and expected-result tests for
Q1–Q6.

If PowerShell blocks environment activation, call the environment's Python
directly instead:

```powershell
.\.venv\Scripts\python.exe tools\build_example.py
.\.venv\Scripts\python.exe tools\vocabulary_coverage.py
.\.venv\Scripts\python.exe -m tools.audit_ontology
.\.venv\Scripts\python.exe -m tools.render_vocabulary_reference
.\.venv\Scripts\python.exe queries\run_queries.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Repository map

| Directory/file | Purpose |
| --- | --- |
| `ontology/` | Ten modular OWL ontology files serialized as Turtle. |
| `shacl/` | Four SHACL shape graphs for machines, events, robots, and itineraries. |
| `reasoning/` | Allen/RCC8 composition and path consistency, robot history, and itinerary overlap reasoning. |
| `data/example.ttl` | Example graph, separate from the ontology modules. |
| `queries/` | One SPARQL 1.1 query per competency question and an RDFLib runner. |
| `tests/` | Unit and end-to-end integration tests, including SHACL fixtures. |
| `tools/` | Reproducible example generation and vocabulary coverage reporting. |
| `docs/` | Design overview, full vocabulary reference, traceability, and reasoning details. |
| `requirements.txt` | Runtime/test dependencies: RDFLib and PySHACL. |

Start with [the ontology overview](docs/ontology_overview.md), then consult the
[vocabulary reference](docs/vocabulary.md), [requirement traceability
checklist](docs/requirements_traceability.md), and [example/query
guide](docs/example_and_queries.md).

## Reasoning model and limits

OWL 2 axioms express class subsumption, property domains and ranges, inverses,
and property characteristics. SHACL checks graph integrity and shape-specific
conditions. Python implements qualitative relation-algebra path consistency,
bounded robot history validation, and itinerary overlap analysis. SPARQL
queries answer the example questions over asserted triples; they do not invoke
OWL or qualitative reasoning automatically. The Q3 wrapper adds definite,
singleton Allen `before` conclusions to its SPARQL results and preserves
ambiguous candidates.

Robot event-history validation assumes a bounded scenario whose supplied event
history is complete for the robot/object being checked. Under general
open-world RDF/OWL semantics, missing information remains unknown. Allen/RCC8
path consistency can prune local candidates and detect contradictions, but it
does not decide global consistency for every possible network. The itinerary
analyzer reports modeled potential risk; it does not predict physical
collisions from geometry or robot kinematics.

## Time convention

The ontology declares `iro:Timepoint`, `iro:Interval`, `iro:hasBeginning`, and
`iro:hasEnd`, but does not define its own timestamp datatype property. The
reasoners use `time:inXSDDateTimeStamp` from OWL-Time, and the example and query
constants use timezone-qualified `xsd:dateTimeStamp` values matching its
standard range. This external IRI is used in data and code without importing or
requiring the full OWL-Time ontology for RDFLib parsing. See [the time
convention](docs/ontology_overview.md#time-representation).

## References

- [RDF 1.1 Concepts](https://www.w3.org/TR/rdf-concepts/) and [RDF Schema 1.1](https://www.w3.org/TR/rdf-schema/), W3C.
- [OWL 2 Structural Specification and Functional-Style Syntax](https://www.w3.org/TR/owl2-syntax/), W3C Recommendation.
- [SHACL](https://www.w3.org/TR/shacl/), W3C Recommendation; [SPARQL 1.1 Query Language](https://www.w3.org/TR/sparql11-query/), W3C Recommendation.
- [Time Ontology in OWL (OWL-Time)](https://www.w3.org/TR/owl-time/), W3C/OGC publication.
- Allen, J. F. (1983), “Maintaining Knowledge about Temporal Intervals,” *Communications of the ACM*, 26(11), 832–843; see also the [course Allen algebra reference](https://www.emse.fr/~zimmermann/Teaching/KRR/allen.html).
- Renz, J. and Nebel, B. (1997), “On the Complexity of Qualitative Spatial Reasoning: A Maximal Tractable Fragment of the Region Connection Calculus,” IJCAI 1997, [paper](https://gki.informatik.uni-freiburg.de/papers/renz-nebel-ijcai97.pdf), Table 1.
- [RDFLib documentation](https://rdflib.readthedocs.io/en/stable/) and [PySHACL documentation](https://github.com/RDFLib/pySHACL).

## AI assistance

We used AI tools to help brainstorm the ontology design, set up initial code scaffolding, draft documentation, and write tests. To ensure accuracy, we verified the implementation using the automated parsing, validation, reasoning, and testing commands listed above. Our team manually reviewed all sources, design choices, and the final submission.
