# Itinerary overlap and potential collision-risk reasoning

Call `reasoning.itinerary_risk.analyze_itinerary_overlaps(graph)` with an
RDFLib graph. The input graph is not changed. Results separate SHACL/temporal
issues, same-robot comparisons excluded from risk analysis, and per-step-pair
`RiskAssessment` records. Assessments include both robots, itineraries, steps,
step places, route segments, spatial regions, candidate RCC8/Allen relations,
classification, and explanation.

## Structure and temporal validation

The analyzer runs the existing itinerary and event SHACL modules first. The
itinerary shapes validate nonempty chains, unique first and terminal steps,
step-to-itinerary membership, reachability, and acyclicity. Event shapes check
the linked move's actor, occurrence, origin, destination, and interval fields.
If SHACL reports a structural violation, comparisons stop. Python adds checks
SHACL does not perform: consecutive step-time order and each step's containment
within every associated `MoveEvent` interval.

When concrete endpoints exist, timestamps use OWL-Time
`time:inXSDDateTimeStamp` and are normalized to UTC. Intervals use `[start,end)`;
consecutive steps may be `before` or `meets`, and step intervals must fit within
their move interval. Concrete timestamps determine the actual Allen relation
and are checked against any qualitative Allen constraints. When timestamps are
missing, the path-consistent Allen candidate set is used. A candidate set
containing both ordered and unordered possibilities remains unknown; it is not
collapsed to a guessed order.

## Spatial comparison

The spatial comparison uses the `SpatialRegion` attached to each step's
`RouteSegment` through `segmentRegion` / `regionOfSegment`. `stepAtPlace` is
returned as context, but a place region is not substituted for a route segment:
a point/place association does not describe the full traversed path. If a step
has no segment region, all RCC8 relations remain possible and the result is
uncertain. The existing RCC8 path-consistency network propagates composition
and preserves disjunctions; an absent RCC8 assertion is never interpreted as
`DC`.

Relations `PO`, `EQ`, `TPP`, `TPPi`, `NTPP`, and `NTPPi` establish shared
interior. `DC` establishes spatial separation. `EC` means boundary contact
without shared interiors and is reported separately. If multiple RCC8
relations remain possible, the candidate set is retained in the assessment.

## Risk classifications

| Classification | Meaning |
| --- | --- |
| `confirmed_potential_collision_risk` | Every remaining spatial candidate has shared interior and every temporal candidate has positive-duration overlap. |
| `possible_potential_collision_risk` | Shared interior and positive-duration overlap are compatible with the candidates, but at least one dimension remains unresolved. |
| `boundary_contact` | `EC` is established and time overlap is established; this is kept separate from shared-interior risk. |
| `possible_boundary_contact` | Boundary contact and time overlap are possible, but not established. |
| `no_risk` | Spatial candidates establish `DC` or exclude shared interior, or temporal candidates establish `before`, `after`, `meets`, or `metBy`. |
| `inconsistent` | A relation candidate set is empty or the qualitative network is inconsistent. |

The term “confirmed” qualifies only the qualitative conditions for a potential
risk: route regions share interior and their intervals overlap for positive
duration. RCC8 regions abstract away robot dimensions, clearances, kinematics,
speed, and actual occupied volume. Itinerary regions may also be coarse. Thus a
potential-risk result is not a prediction or proof of a physical collision.
Conversely, `no_risk` is relative to the supplied route-region and interval
model; it does not certify real-world safety.

## Limits and use

The analyzer assumes robot and itinerary identity is explicitly typed or
inferable through `rdfs:subClassOf` statements in the input graph. It does not
load ontology imports or run a general OWL reasoner. It compares only itineraries
that can be associated with typed Robots through `followedBy` (or its inverse)
or a linked MoveEvent actor. Same-robot itinerary pairs are listed in
`excluded_same_robot` and are not assessed as inter-robot risk.

Run this test module and the earlier suites from the project root:

```powershell
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

