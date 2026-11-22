# Example graph and competency questions

## Scenario

`data/example.ttl` describes a small production cell. A feeder supplies an
assembler through a physical cable joining the feeder output to the assembler
input. Two robots operate in the cell. Robot A picks a workpiece box in the
warehouse, moves through a shared corridor to the packaging cell, and releases
the box. Its holding episode begins at the pick time and ends at release; the
box's availability intervals stop and resume at those same boundaries. A clamp
tool is available in the warehouse and has a clamping function. The robots'
itineraries each contain three ordered steps and share the corridor region
during the same interval. Their route regions are related by RCC8 `PO`, so the
itinerary analyzer reports a confirmed **potential collision risk**. This is a
qualitative risk indicator, not a prediction that the robots physically
collide.

The graph also has separate, isolated interval pairs demonstrating all 13
Allen relations and all eight RCC8 base relations. They make relation-vocabulary
coverage explicit without asserting that the demonstration pairs are related
to the operational route scenario.

## Time representation

The ontology modules declare `hasBeginning` and `hasEnd`, but no timestamp
datatype property. The existing behavior and itinerary reasoners default to
OWL-Time `time:inXSDDateTimeStamp`. The example uses that predicate everywhere
with timezone-qualified `xsd:dateTime` values in UTC. This choice preserves the
ten ontology modules and uses the predicate already expected by both reasoners.
The example has no `timeValue` property because that property is not declared
in the approved ontology.

Intervals use the half-open convention `[begin, end)`. Thus the pick at 10:00
can end an availability episode and begin a holding episode at 10:00 without
overlap; the same instant is also the start of Robot A's move. A robot is not
asserted to remain at the move destination for the whole movement interval:
location episodes state known endpoints and the itinerary steps represent the
route portions.

## Run the queries

From the `industrial-robot-ontology` directory:

```powershell
..\.venv\Scripts\python.exe queries\run_queries.py
```

The six SPARQL 1.1 queries are in `queries/`. `queries/run_queries.py` loads the
static graph and executes a selected query with `run_query(graph, "Q1")` through
`run_query(graph, "Q6")`. RDFLib executes the asserted graph as-is; these
queries do not automatically apply OWL entailments or Allen/RCC8 path
consistency. The `run_q3_with_reasoning` wrapper is documented below for Q3.

Expected results for this example:

| Question | Expected result |
| --- | --- |
| Q1: available tools at the warehouse at 09:30 UTC | `clampTool` |
| Q2: Robot A's location at 10:03 UTC | `sharedCorridor` |
| Q3: Robot A events before its move to packaging | `inspectionAction` (point-timed) and `inspectionEvent` (interval-timed) |
| Q4: places in the itinerary for `moveEventA` | `warehouse`, `sharedCorridor`, `packagingCell`, in that order |
| Q5: machines with `pickFunction` | `robotA` |
| Q6: distinct robots co-located during overlapping intervals | `robotA`, `robotB`, `sharedCorridor`, 10:02–10:04 UTC |

Q3 uses a strict timestamp comparison for point-timed events and an asserted
Allen `before` relation for interval-timed events. The `run_q3_with_reasoning`
wrapper also adds interval events whose candidate set becomes exactly
`{before}` after Allen path consistency. It preserves unresolved disjunctions
and does not return events that are only possibly before the move. The wrapper
is bound to this example's `robotA` and `packagingCell`; adapt those bindings
for other scenarios.

## Validate the graph

Run the complete unit and integration suite from this directory:

```powershell
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The integration tests parse the graph, validate it against all four SHACL
modules, validate the robot history, check Allen and RCC8 path consistency,
analyze itinerary overlap, verify direct instance/property coverage, and check
the expected values of Q1–Q6. Q3 also has a test where `before` is derived
through a third interval. The ontology coverage check reads only explicitly
asserted `rdf:type` and property triples: it does not count inferred triples.

The example is reproducible with:

```powershell
..\.venv\Scripts\python.exe tools\build_example.py
```

## Assumptions and limits

- The graph is a bounded, complete example for the particular pick/move/release
  history. Missing facts in a general RDF graph are still unknown, not false.
- `RobotLocation`, availability, holding, and itinerary intervals are explicit
  records. OWL domain/range and inverse axioms do not validate temporal
  consistency by themselves; SHACL and Python perform those checks.
- RCC8 relates qualitative `SpatialRegion` individuals. `PO` on the two route
  regions means their interiors overlap at the modeled level; the graph does
  not encode geometry, robot footprint, speed, clearance, or localization
  uncertainty.
- The qualitative reasoner preserves disjunction and checks path consistency;
  path consistency alone is not a guarantee of global consistency for an
  arbitrary qualitative network.
- Q1, Q2, Q3, and Q6 cast `xsd:dateTimeStamp` lexical values to `xsd:dateTime`
  for RDFLib-compatible value comparisons; the timezone offset is retained.
  They answer from explicitly asserted location/availability intervals and do
  not infer locations from movement events.
