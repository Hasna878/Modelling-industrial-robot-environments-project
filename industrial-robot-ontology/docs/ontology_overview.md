# Ontology overview and architecture

## Scope

The ontology models knowledge needed to describe an industrial facility and
reason about machines, agents, places, time, events, and itineraries. The
ontology modules define reusable classes/properties and OWL axioms; `data/`
contains example individuals. Validation and computational rules that are
outside practical OWL 2 DL expressivity are implemented separately in SHACL and
Python.

The project uses the namespace
`https://example.org/industrial-robot-ontology#` (`iro:`). Module ontology IRIs
are under `https://example.org/industrial-robot-ontology/`.

## Module descriptions

| Module | Responsibility |
| --- | --- |
| `core.ttl` | Foundational `Entity`, `Agent`, and `PhysicalObject` classes. |
| `time.ttl` | `Timepoint`, `Interval`, `hasBeginning`, and `hasEnd`. |
| `allen.ttl` | The 13 Allen interval-relation object properties, inverses, and core OWL characteristics. |
| `space.ttl` | Places, place subparts, spatial regions, and route segments. |
| `rcc8.ttl` | The eight RCC8 relation properties and inverses. |
| `functions.ttl` | The `Function` class used by systems and actions. |
| `machines.ttl` | Systems, machines, tools, connection points/connections, downstream relations, and system functions. |
| `events.ttl` | Events, actions, move events, participants/actors, event time/place, and system/function triggering links. |
| `robots.ttl` | Robot class; pick/release; location, holding, and availability records. |
| `itineraries.ttl` | Itineraries, steps, successor links, route segments, followers, moves, and actions along routes. |

Each module has its own ontology IRI and imports its prerequisites. The local
dependency graph is acyclic:

```text
core
├── time ── allen
├── space ── rcc8
├── functions ── machines ── events ── robots
│                         └── events ── itineraries
└── itineraries also imports time and space
```

`machines.ttl` also imports `core.ttl` and `functions.ttl`; `events.ttl`
imports `machines.ttl`, `time.ttl`, and `space.ttl`; `robots.ttl` imports
`machines.ttl` and `events.ttl`. `itineraries.ttl` imports `core.ttl`,
`time.ttl`, `space.ttl`, and `events.ttl`. The `allen.ttl` and `rcc8.ttl`
modules are separately composed when building the complete ontology graph; they
are not needed as imports by the general `events.ttl` vocabulary.

## Main class relationships

- `Entity` is the general root for represented domain individuals.
- `Agent` and `PhysicalObject` are subclasses of `Entity`.
- `System` is a `PhysicalObject`; `Machine` and `Tool` are subclasses of
  `System`. `Robot` is both a `Machine` and an `Agent`.
- `Connection` is a `PhysicalObject`; `ConnectionPoint` is an `Entity`.
- `Place`, `SpatialRegion`, and `RouteSegment` are separate concepts. Places
  can have qualitative regions; itinerary segments can have route regions.
- `Event` is an `Entity`; `Action` is an `Event`; `MoveEvent` is an `Action`.
  Pick and release events specialize `Action`.
- `Timepoint` and `Interval` are `Entity` subclasses. A location, holding,
  availability, or itinerary-step record references an interval.
- `LocationAssertion` and `RobotLocation` are separate so generic entity
  locations and robot locations remain distinguishable. `RobotLocation` has
  an OWL existential restriction to a Robot; SHACL requires the explicit
  `locationOfEntity` data value.

The full class tree, each property’s declared domain/range/inverse and
characteristics, and an example assertion for every term are in
[`vocabulary.md`](vocabulary.md). Each term also carries English `rdfs:label`
and `rdfs:comment` annotations in its ontology module.

## Core semantic choices

### Machines and connections

`hasInput` and `hasOutput` are subproperties of `hasConnectionPoint`; every
input/output therefore participates in the general system-connection-point
model. A `Connection` has two named endpoint properties. SHACL checks exactly
one `connectionPointA` and one `connectionPointB` typed as `ConnectionPoint`.
It also checks that a declared downstream pair is linked from the upstream
machine's output to the downstream machine's input, in either endpoint order.
Endpoint identity is not globally declared different in OWL.

### Functions, systems, and actions

`hasFunction` links a `System` to a capability. An `Action` can `realizesFunction`
and separately identify a `triggeredBySystem`; SHACL checks that the triggering
system has the function realized by the action. `hasActor` describes the agent
performing an action and is distinct from the system that triggers it.

### Robot state and behavior

Location assertions, holding episodes, and availability episodes refer to
intervals. A pick/release event identifies its object and actor. The Python
validator checks pick availability and co-location, rejects duplicate holding,
checks movement endpoints and carried objects, and validates release ordering.
It returns derived state separately and does not write it into the input graph.
Intervals are interpreted as half-open `[start,end)` in the event-history and
route analysis.

### Time representation

The project-specific ontology defines temporal entities and interval endpoints
but no timestamp datatype property. Python reasoners and the example use
`time:inXSDDateTimeStamp`; SPARQL query literals also contain timezone
information. The external predicate IRI can appear in RDF without importing
OWL-Time for RDFLib to parse it. Full OWL-Time range axioms are not part of the
project import closure, so an OWL reasoner using the standard range semantics
would need the OWL-Time ontology loaded as well.

The example timestamps and Q1/Q2 `VALUES` literals are typed as
`xsd:dateTimeStamp`, whose timezone is mandatory and which matches the standard
range of `time:inXSDDateTimeStamp`. No local ontology vocabulary change is
needed. The project uses the property IRI but does not load the complete
external OWL-Time ontology into its local import closure; if an OWL reasoner is
expected to apply OWL-Time's domain/range axioms, that ontology should be loaded
as an additional ontology document.

### Qualitative time and space

The Allen module has all 13 base relations. `before` and `after` are transitive;
inverse pairs are declared. `equalsInterval` is symmetric and transitive but
not globally reflexive in OWL. RCC8 has all eight base relations, symmetric
properties where defined, inverse `TPP`/`TPPi` and `NTPP`/`NTPPi`, and symmetric
transitive `EQ`. Neither calculus declares its base relations mutually
disjoint in OWL. Python supplies reflexivity for entities admitted to a
particular valid relation network, consistency checking, inverse normalization,
table composition, and path consistency.

Allen composition is exhaustively derived from weak orderings of six endpoints
for three nonempty intervals; the test suite builds an independent table using
separate endpoint comparisons and checks all 169 cells. RCC8 composition is
transcribed from Renz and Nebel (1997), Table 1, converting `DR` to
`{DC, EC}`, `PP` to `{TPP, NTPP}`, and converses to their base sets. All 64 cells
were compared against the published table during this audit; automated tests
also check the complete table structure, converse consistency, identity cells,
and representative disjunctions.

Path consistency is a local consistency algorithm, not a complete global
consistency decision procedure for arbitrary relation networks. Unknown
relations remain universal candidate sets rather than becoming `DC` or `before`.

### Itineraries and potential collision risk

SHACL checks each itinerary is one reachable acyclic step chain with one first
and terminal step and validates ownership. Python checks concrete temporal
ordering and containment in the associated movement interval, then compares
different robots' step regions and intervals. The reported risk requires
qualitative shared interior and positive-duration temporal overlap. `EC` is
reported separately. Regions are coarse qualitative models, not exact swept
volumes; the result is not a physical collision prediction.

## Technologies and responsibility boundaries

| Technology | Responsibility here | Does not do here |
| --- | --- | --- |
| OWL 2 | Class hierarchy, domain/range typing implications, inverse properties, functional/transitive/symmetric characteristics, the RobotLocation existential restriction. | Does not enforce all closed-world record/cardinality/time consistency checks or the full Allen/RCC8 relation algebra. |
| SHACL + SHACL-SPARQL | Explicit graph integrity: connection endpoint counts/correspondence, event fields/actors, robot state record fields, itinerary ownership/chain/cycle/reachability, trigger/function consistency. | Does not supply Allen/RCC8 composition or event-history state transitions. |
| Python | Allen/RCC8 qualitative networks; UTC-normalized event history; half-open interval behavior; itinerary timing and qualitative overlap risk. | Does not perform unrestricted OWL 2 DL entailment or infer physical geometry/kinematics. |
| SPARQL 1.1 | Six competency query patterns over the example graph's explicit triples and timestamps. | Does not call the OWL reasoner, SHACL validator, or relation-algebra path-consistency procedure. |

## OWL 2 DL audit status

A static structural review found only named classes/object properties, named
domain/range and inverse axioms, standard property characteristics, and a
simple existential restriction on `RobotLocation`. No property chains, keys,
property disjointness, or cardinality restrictions on non-simple properties
are used. These constructs are compatible with the OWL 2 DL design restrictions
on their face. Turtle parsing and project-specific structural assertions pass.

This is not a formal OWL 2 DL profile check: no OWLAPI/HermiT/ELK/other OWL
reasoner is declared or installed in the current environment. If the evaluator
requires a machine-checked profile report, run an OWL 2 DL parser/reasoner over
the merged ten-module closure before submission. The audit therefore does not
claim reasoner-verified OWL 2 DL conformance or general ontology consistency.
