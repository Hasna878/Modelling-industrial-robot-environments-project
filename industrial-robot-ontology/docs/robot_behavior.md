# Robot behavior and event-history validation

`reasoning.robot_behavior.validate_robot_history(graph)` reads an RDFLib graph
and returns a `BehaviorReport`. It never mutates the graph. `explicit_triples`
records the input graph snapshot; `derived_facts`, `errors`, and `unknowns` are
separate outputs. A report conforms only when it has neither errors nor
unknowns; `has_violations` reports definite errors independently.

## Time and locations

The behavior validator reads timestamps on `Timepoint` nodes through the
standard OWL-Time `time:inXSDDateTimeStamp` property
(`http://www.w3.org/2006/time#inXSDDateTimeStamp`). The current ontology module
defines Timepoint and Interval endpoints but no timestamp datatype property;
using this standard property avoids adding vocabulary to the approved ontology.
Callers can supply another timestamp predicate with `timestamp_property=`.
Only timezone-qualified dateTime values are accepted; they are normalized to
UTC. Every interval in the input graph must have one beginning and end and a
strictly increasing timestamp.

Location, holding, and availability records denote half-open intervals
`[start,end)`. At a pick instant, availability is checked immediately before
the punctual event (the left limit): an availability episode ending at that
instant is eligible, and the holding episode starts at the same boundary.
Therefore the two state intervals do not overlap. A release at a movement end
is processed after the movement reaches its destination. At equal timestamps,
completed moves are applied first, punctual actions are validated as a batch,
and moves beginning at that time are started last. Multiple pick/release events
for one object at the same time are reported as ambiguous; RDF iteration order
never chooses a winner. Simultaneous moves by one robot that specify different
transitions or destinations are also reported as ambiguous.

Robot locations come from `RobotLocation` / `LocationAssertion` records or a
validated earlier movement endpoint. For a move, the validator checks the
origin at the interval beginning and the destination at its end. If no
destination location assertion exists, a successful move yields a separate
`robot_location_transition` derived fact at the end. It does not treat the
destination as occupied throughout the movement. An availability episode can
establish the object's place at pick time when no object location assertion is
present. Holding establishes the object's co-location with its robot at
release. Intermediate route geometry is unknown.

## Behavior checks

- Pick requires a typed Robot actor, a PhysicalObject, co-location at the event
  place, an availability episode at that place/time, and no current holder.
  A valid pick starts a derived HoldingEpisode unless a matching explicit one
  is present. Repeated picks and picks of unavailable objects are violations.
- Move requires its actor to be at `fromPlace` at the start. The end location
  must match `toPlace` or is recorded as a derived transition. Objects held
  during the movement receive a `carried_during_move` derived fact for only
  the overlap between holding and movement intervals.
- Release requires a preceding pick of the same object by the same robot and
  current holding state. It checks the release place, closes a derived holding
  episode when needed, and derives an availability episode beginning at
  release unless a matching explicit episode starts then.
- Explicit overlapping locations at different places, overlapping holders,
  availability during holding, invalid intervals, and inconsistent move
  endpoints are reported as errors.

## Open-world behavior and bounded histories

RDF/OWL is open-world: absence of a location or availability record is reported
as insufficient information, not as a false proposition. If no availability
episode covers a pick, but the object has no availability history at all, the
validator reports unknown. If the graph contains an availability history that
does not cover the pick, it reports a violation under the bounded-scenario
assumption that the supplied episode history is complete.

Likewise, a release without an earlier PickEvent is a violation only under the
assumption that the supplied event history is complete for that robot/object
scenario. Explicit RDF types are required or must be inferable through
`rdfs:subClassOf` triples present in the input graph. If the graph does not
establish a required type, the validator reports unknown rather than treating
absence as false. This validator does not run a general OWL reasoner. The
qualitative Allen module remains useful for
intervals known only through relations; this event-history validator requires
concrete timestamps and does not manufacture them from Allen relations.

## Limitations

The model has no trajectory coordinates or route path in this step, so the
validator can report that an object was carried with its robot but cannot
validate intermediate positions. A move's declared origin and destination are
treated as its intended transition; absent endpoint location assertions, the
destination transition is inferred once the origin is verified. The algorithm
validates a bounded history, not every possible interpretation of a partial
OWL graph. It does not perform itinerary collision detection.

Run behavior tests and the prior suites from the project root:

```powershell
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

