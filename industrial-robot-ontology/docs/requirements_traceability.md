# Original assignment requirements: traceability checklist

The source is the supplied homework instruction text
(`Pasted text.txt`, attached in the conversation), which points to the course
homework page. The short workspace `Instructions.txt` is a delivery note, not
the full assignment. This checklist follows the full supplied assignment text.

| Requirement | Implementation | Tests / validation | Status and limitation |
| --- | --- | --- | --- |
| Formal class/property specification with axioms | `ontology/*.ttl`; `docs/vocabulary.md` | RDFLib parsing, ontology-vocabulary assertions in integration tests | Covered. A static OWL 2 DL review passed; no OWL 2 DL reasoner/profile checker is installed, so formal profile conformance remains unverified. |
| Separate modules for time, space, itinerary, machines, robots, functions, events | `ontology/core.ttl`, `time.ttl`, `allen.ttl`, `space.ttl`, `rcc8.ttl`, `functions.ttl`, `machines.ttl`, `events.ttl`, `robots.ttl`, `itineraries.ttl` | `tools/vocabulary_coverage.py`; module parse/import audit | Covered; imports resolve to local module ontology IRIs and form an acyclic graph. |
| Systems and machine connection points | `ontology/machines.ttl`; `shacl/machines-shapes.ttl` | `tests/test_shacl.py`; example integration SHACL | Covered. SHACL checks endpoint typedness and counts; the example has feeder-output to assembler-input cable. |
| Machine output/input are connection points | `hasInput`, `hasOutput` subproperties of `hasConnectionPoint` in `machines.ttl` | Structural graph review; example assertions | Covered by OWL subproperty semantics and explicit example assertions. |
| Downstream machine linked through upstream output/downstream input | `directlyDownstreamOf`, endpoint properties; machine SHACL | `test_valid_machine_connection`, reversed endpoint, invalid downstream, and missing-endpoint tests | Covered for explicitly asserted pair/endpoint facts. OWL alone does not generate or enforce the connection. |
| Machines and tools have functions that can be triggered to produce actions | `functions.ttl`, `machines.ttl`, `events.ttl`; `events-shapes.ttl` | Trigger consistency valid/invalid SHACL tests; example graph | Covered by capability/action links and SHACL trigger-function consistency. No hierarchical function taxonomy is added. |
| Robots can pick and move; must pick before release; cannot be picked again while held | `robots.ttl`; `reasoning/robot_behavior.py`; `robot_behavior.md` | `tests/test_robot_behavior.py`; example integration | Covered as bounded-history Python rules, not OWL entailment. Completeness of the supplied history is assumed when treating missing prior picks as errors. |
| Robot location at a point; move start/end locations | `RobotLocation`, `LocationAssertion`, `MoveEvent`; behavior reasoner | Robot-location SHACL/tests and behavior move endpoint tests | Covered for stated locations and timestamped movements. Intermediate movement locations require itinerary/route assertions; no continuous trajectory is modeled. |
| Picking co-location, carrying with robot, release at robot location and object availability | Robot behavior model and `data/example.ttl` | Pick/move/release, carried object, release, availability tests; integration test | Covered in Python under bounded history; derived facts are returned separately. Missing facts in partial graphs remain unknown. |
| Places, place hierarchy, warehouses/logistics platforms, general spatial relations | `space.ttl` | Example parse, term coverage, RCC8/network tests | Covered by Place/Warehouse/LogisticsPlatform, transitive `subpartOf`, region association, and RCC8. No coordinates/geometries are modeled. |
| Timepoints, intervals, Allen relations, inverses, composition | `time.ttl`, `allen.ttl`, `reasoning/allen.py`, `network.py` | Independent endpoint-ordering verification of all 169 Allen cells; inverse/path-consistency tests | Covered. Path consistency is not a complete global-consistency algorithm. |
| Events/actions occur at points or intervals, at places, and involve participants | `events.ttl`; event SHACL | SHACL event tests; example graph | Covered. Timestamp and qualitative Allen assertions are separate representations; the system does not infer concrete timestamps from Allen relations. |
| RCC8 base relations, inverses, composition | `rcc8.ttl`, `reasoning/rcc8.py` | All 64 cells manually checked against Renz & Nebel Table 1; automated representative cells, converse, table-completeness tests | Covered by the table implementation. The independent table source review is documented; code tests do not individually assert every source cell. |
| Itineraries connect space/time/agents/actions/events and detect overlap/crossing | `itineraries.ttl`, `reasoning/itinerary_risk.py`, itinerary SHACL | Cycle/reachability/time compatibility and route risk tests; example integration | Covered as route-region and interval overlap. Spatial results are potential-risk approximations and do not prove physical crossing/collision. |
| Six competency questions | `queries/q1_*.rq` through `q6_*.rq`; `queries/run_queries.py` | Integration tests check expected resource values and an inferred-before Q3 case | All six return expected example values. `run_q3_with_reasoning` combines SPARQL results with definite singleton `before` conclusions from Allen path consistency; it leaves possible-before disjunctions unresolved. |
| Example Turtle graph instantiates every class and property | `data/example.ttl`; `tools/vocabulary_coverage.py` | `test_every_ontology_class_has_an_explicit_instance`; `test_every_ontology_property_is_used_by_an_asserted_triple` | Covered explicitly: 28/28 classes and 81/81 object properties; there are no declared ontology datatype properties. |
| Natural-language labels/comments, term descriptions, usage examples | `rdfs:label`/`rdfs:comment` in ontology modules; `docs/vocabulary.md`, `docs/ontology_overview.md`, `docs/example_and_queries.md` | Annotation completeness checked during prior module steps; final vocabulary coverage and integration checks | Covered. Examples are drawn from the example graph; annotations are term-level definitions. |
| Documentation separated by aspect and explain choices | `docs/*.md`, README | Documentation and command audit | Covered in Markdown, which the assignment allows as an alternative to HTML/PDF. |
| Git-based reproducible delivery; avoid temporary artifacts | `.gitignore`, `requirements.txt`, README | Full test and generation commands; filesystem audit | Project has no environment/cache artifacts inside its directory; parent workspace contains a `.venv` and `Instructions.txt`, which are outside the project. No repository was pushed. |

## Cross-cutting caveats

- The homework source uses “rules” broadly. This project splits rules by
  responsibility: OWL axioms for logical characteristics, SHACL for graph
  integrity, and Python for qualitative composition and event-history rules.
  It does not provide SWRL rule files.
- `time:inXSDDateTimeStamp` is used as an external OWL-Time predicate and all
  example/query timestamps use timezone-qualified `xsd:dateTimeStamp` values.
  The complete OWL-Time ontology is not imported; its domain/range axioms must
  be loaded separately if full OWL-Time entailment is required.
- The assignment suggests delivering a repository link by email. This audit
  does not publish or push the repository; the team must choose an appropriate
  Git host and send the link if that is still the required submission route.
