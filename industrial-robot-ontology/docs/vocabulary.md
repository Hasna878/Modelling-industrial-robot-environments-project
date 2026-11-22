# Vocabulary reference

This reference is generated from the English `rdfs:label` and
`rdfs:comment` annotations in all ten ontology modules. Each row includes
an explicit assertion from `data/example.ttl`; it does not imply that the
example triple is inferred or that the complete OWL semantics have been
materialized.

**Inventory:** 28 classes, 81 properties.

## Classes

| Class | Parent classes | Meaning | Example individual |
| --- | --- | --- | --- |
| `Action` | `Event` | An event involving an actor and potentially having an impact on the environment. | `inspectionAction` |
| `Agent` | `Entity` | An entity that can act or participate in events. | `robotB` |
| `AvailabilityEpisode` | `Entity` | A record that a physical object is available at a place during an interval. | `boxAvailableAfterRelease` |
| `Connection` | `PhysicalObject` | A physical link, such as a cable, clip, screw, or wire, that connects system connection points. | `powerCable` |
| `ConnectionPoint` | `Entity` | A point on a system, such as a slot, port, plug hole, input, or output, through which a connection can be made. | `assemblerOutput` |
| `Entity` | — | A general individual represented in the industrial environment model. | `powerCable` |
| `Event` | `Entity` | Something that occurs at a time or over an interval, at a place, and may involve participants. | `inspectionAction` |
| `Function` | `Entity` | A capability that is present in a system and can be triggered to produce an action. | `moveFunction` |
| `HoldingEpisode` | `Entity` | A record that a robot holds a physical object during an interval. | `boxHolding` |
| `Interval` | `Entity` | A bounded temporal extent with a beginning and an end. | `allenequalsIntervalA` |
| `Itinerary` | `Entity` | An ordered route composed of itinerary steps and optionally associated with an agent, a movement event, or actions along the route. Exactly one first and terminal step, acyclicity, reachability of all steps, temporal coherence, movement compatibility, and overlap detection are intended for later SHACL and Python validation. | `itineraryB` |
| `ItineraryStep` | `Entity` | A step in an itinerary, associated with a place, a temporal interval, and optionally a route segment. Membership, sequence continuity, acyclicity, reachability, and temporal ordering are intended for later SHACL and Python validation. | `stepA1` |
| `LocationAssertion` | `Entity` | A time-qualified record that an entity is at a place during an interval. | `boxAtWarehouse` |
| `LogisticsPlatform` | `Place` | A place organized to support logistics activities. | `loadingBay` |
| `Machine` | `System` | A system used as a machine in an industrial environment. | `feeder` |
| `MoveEvent` | `Action` | An action in which an actor or moving entity moves from an origin place to a destination place. | `moveEventB` |
| `PhysicalObject` | `Entity` | A physical entity that may be manipulated or connected to other physical entities. | `powerCable` |
| `PickEvent` | `Action` | An action in which a robot picks a physical object. | `pickEventA` |
| `Place` | `Entity` | A location in an industrial environment that may be associated with a spatial region. | `plant` |
| `ReleaseEvent` | `Action` | An action in which a robot releases a physical object. | `releaseEventA` |
| `Robot` | `Machine`, `Agent` | An industrial robot that is modeled as both a machine and an agent. | `robotB` |
| `RobotLocation` | `LocationAssertion` | A location assertion that describes a robot. OWL requires a robot as the described entity; later SHACL validation will require that this value is explicitly present in the data graph. | `robotAAtPackaging` |
| `RouteSegment` | `Entity` | A portion of an itinerary associated with a spatial region for route comparison. | `segmentA1` |
| `SpatialRegion` | `Entity` | A qualitative spatial region associated with a place or route segment. | `rcc8DCA` |
| `System` | `PhysicalObject` | A physical system that may have connection points and functions. | `clampTool` |
| `Timepoint` | `Entity` | An instant in time used to locate events or interval boundaries. | `allenafterABegin` |
| `Tool` | `System` | A physical system used as a tool and potentially available at a place. | `clampTool` |
| `Warehouse` | `Place` | A place used for storing goods or materials. | `warehouse` |

## Object and datatype properties

| Property | Domain | Range | Inverse | Characteristics | Meaning | Example assertion |
| --- | --- | --- | --- | --- | --- | --- |
| `DC` | `SpatialRegion` | `SpatialRegion` | — | symmetric | Relates spatial regions that do not share points. | `rcc8DCA DC rcc8DCB` |
| `EC` | `SpatialRegion` | `SpatialRegion` | — | symmetric | Relates spatial regions whose boundaries touch while their interiors do not overlap. | `rcc8ECA EC rcc8ECB` |
| `EQ` | `SpatialRegion` | `SpatialRegion` | — | transitive, symmetric | Relates spatial regions with the same spatial extent; symmetric and transitive in OWL. Reflexivity for valid spatial regions is handled by the qualitative reasoner. | `rcc8EQA EQ rcc8EQB` |
| `NTPP` | `SpatialRegion` | `SpatialRegion` | `NTPPi` | — | Relates a region that is a proper part of another without touching its boundary. | `rcc8NTPPA NTPP rcc8NTPPB` |
| `NTPPi` | `SpatialRegion` | `SpatialRegion` | `NTPP` | — | Relates a region that non-tangentially contains another; inverse of NTPP. | `rcc8NTPPB NTPPi rcc8NTPPA` |
| `PO` | `SpatialRegion` | `SpatialRegion` | — | symmetric | Relates spatial regions whose interiors overlap, where neither region contains the other. | `rcc8POA PO rcc8POB` |
| `TPP` | `SpatialRegion` | `SpatialRegion` | `TPPi` | — | Relates a region that is a proper part of another and touches its boundary. | `rcc8TPPA TPP rcc8TPPB` |
| `TPPi` | `SpatialRegion` | `SpatialRegion` | `TPP` | — | Relates a region that tangentially contains another; inverse of TPP. | `rcc8TPPB TPPi rcc8TPPA` |
| `actorIn` | `Agent` | `Action` | — | — | Relates an agent to an action it performs; inverse of hasActor. | `robotB actorIn moveEventB` |
| `after` | `Interval` | `Interval` | `before` | transitive | Relates an interval to an interval that ended before the first interval began; inverse of before. | `allenafterA after allenafterB` |
| `alongItinerary` | `Action` | `Itinerary` | — | — | Relates an action to the itinerary along which it occurs; inverse of hasAction. | `pickEventA alongItinerary itineraryA` |
| `atPlace` | `LocationAssertion` | `Place` | — | functional | Identifies the place in a location assertion; at most one place is specified per assertion. | `boxAtWarehouse atPlace warehouse` |
| `atTimepoint` | `Event` | `Timepoint` | — | — | Relates an event to a timepoint at which it occurs. | `inspectionAction atTimepoint inspectionActionPoint` |
| `availabilityOfObject` | `AvailabilityEpisode` | `PhysicalObject` | — | functional | Identifies the physical object available during an episode; at most one object is specified per episode. | `boxAvailableAfterRelease availabilityOfObject workpieceBox` |
| `availableAt` | `AvailabilityEpisode` | `Place` | — | functional | Identifies the place where an object is available during an episode; at most one place is specified per episode. | `boxAvailableAfterRelease availableAt packagingCell` |
| `availableDuring` | `AvailabilityEpisode` | `Interval` | — | functional | Identifies the interval during which an object is available; at most one interval is specified per episode. | `boxAvailableAfterRelease availableDuring postReleaseAvailabilityInterval` |
| `before` | `Interval` | `Interval` | `after` | transitive | Relates an interval to an interval that begins after the first interval has ended. | `allenafterB before allenafterA` |
| `connectionPointA` | `Connection` | `ConnectionPoint` | — | — | Relates a physical connection to one endpoint connection point; endpoint ordering is arbitrary. | `powerCable connectionPointA feederOutput` |
| `connectionPointB` | `Connection` | `ConnectionPoint` | — | — | Relates a physical connection to its other endpoint connection point; endpoint ordering is arbitrary. | `powerCable connectionPointB assemblerInput` |
| `connectionPointOf` | `ConnectionPoint` | `System` | — | — | Identifies the system to which a connection point belongs; inverse of hasConnectionPoint. | `assemblerOutput connectionPointOf assembler` |
| `contains` | `Interval` | `Interval` | `during` | — | Relates an interval that strictly contains another interval; inverse of during. | `allencontainsA contains allencontainsB` |
| `directlyDownstreamOf` | `Machine` | `Machine` | `hasDirectUpstream` | — | Relates a machine to the machine immediately upstream of it in a production line. | `assembler directlyDownstreamOf feeder` |
| `during` | `Interval` | `Interval` | `contains` | — | Relates an interval that lies strictly within another interval. | `allencontainsB during allencontainsA` |
| `duringInterval` | `Event` | `Interval` | — | — | Relates an event to the interval during which it occurs. | `inspectionEvent duringInterval inspectionInterval` |
| `equalsInterval` | `Interval` | `Interval` | — | transitive, symmetric | Relates intervals with the same temporal coverage; symmetric and transitive in OWL. Reflexivity for valid intervals is handled by the qualitative reasoner. | `allenequalsIntervalA equalsInterval allenequalsIntervalB` |
| `finishedBy` | `Interval` | `Interval` | `finishes` | — | Relates an interval that ends with another interval but begins earlier; inverse of finishes. | `allenfinishedByA finishedBy allenfinishedByB` |
| `finishes` | `Interval` | `Interval` | `finishedBy` | — | Relates an interval that ends with another interval but begins later. | `allenfinishedByB finishes allenfinishedByA` |
| `followedBy` | `Itinerary` | `Agent` | `followsItinerary` | — | Relates an itinerary to an agent that follows it; inverse of followsItinerary. | `itineraryB followedBy robotB` |
| `followsItinerary` | `Agent` | `Itinerary` | — | — | Relates an agent to an itinerary it follows; inverse of followedBy. | `robotB followsItinerary itineraryB` |
| `forMove` | `Itinerary` | `MoveEvent` | `hasItinerary` | — | Relates an itinerary to the movement event it describes; compatibility between the itinerary and movement event is checked later. | `itineraryB forMove moveEventB` |
| `fromPlace` | `MoveEvent` | `Place` | — | functional | Relates a move event to its origin place; at most one origin is allowed. | `moveEventB fromPlace loadingBay` |
| `functionOf` | `Function` | `System` | — | — | Identifies a system that possesses this function; inverse of hasFunction. | `moveFunction functionOf robotA` |
| `hasAction` | `Itinerary` | `Action` | `alongItinerary` | — | Relates an itinerary to an action performed along the route; inverse of alongItinerary. | `itineraryA hasAction moveEventA` |
| `hasActor` | `Action` | `Agent` | `actorIn` | — | Relates an action to the agent that performs it. | `inspectionAction hasActor robotA` |
| `hasAvailabilityEpisode` | `PhysicalObject` | `AvailabilityEpisode` | `availabilityOfObject` | — | Relates a physical object to an episode during which it is available. | `clampTool hasAvailabilityEpisode clampAvailable` |
| `hasBeginning` | `Interval` | `Timepoint` | — | functional | Relates an interval to its beginning timepoint; at most one beginning is allowed. | `allenequalsIntervalA hasBeginning allenequalsIntervalABegin` |
| `hasConnectionPoint` | `System` | `ConnectionPoint` | `connectionPointOf` | — | Relates a system to one of its connection points. | `feeder hasConnectionPoint feederOutput` |
| `hasDirectUpstream` | `Machine` | `Machine` | — | — | Relates a machine to the machine immediately downstream of it; inverse of directlyDownstreamOf. | `feeder hasDirectUpstream assembler` |
| `hasEnd` | `Interval` | `Timepoint` | — | functional | Relates an interval to its ending timepoint; at most one end is allowed. | `allenequalsIntervalA hasEnd allenequalsIntervalAEnd` |
| `hasFunction` | `System` | `Function` | `functionOf` | — | Relates a system to a capability that it possesses. | `clampTool hasFunction clampingFunction` |
| `hasHoldingEpisode` | `Robot` | `HoldingEpisode` | `heldByRobot` | — | Relates a robot to an episode during which it holds an object. | `robotA hasHoldingEpisode boxHolding` |
| `hasHoldingEpisodeFor` | `PhysicalObject` | `HoldingEpisode` | — | — | Relates a physical object to an episode during which it is held; inverse of heldObject. | `workpieceBox hasHoldingEpisodeFor boxHolding` |
| `hasInput` | `Machine` | `ConnectionPoint` | — | — | Relates a machine to its input connection point; a machine input is also a connection point of that machine. | `assembler hasInput assemblerInput` |
| `hasItinerary` | `MoveEvent` | `Itinerary` | — | — | Relates a movement event to an itinerary describing it; inverse of forMove. | `moveEventB hasItinerary itineraryB` |
| `hasLocationAssertion` | `Entity` | `LocationAssertion` | `locationOfEntity` | — | Relates an entity to a time-qualified assertion of its location. | `robotB hasLocationAssertion robotBAtLoading` |
| `hasOutput` | `Machine` | `ConnectionPoint` | — | — | Relates a machine to its output connection point; a machine output is also a connection point of that machine. | `feeder hasOutput feederOutput` |
| `hasParticipant` | `Event` | `Agent` | `participantIn` | — | Relates an event to an agent involved in it. | `inspectionEvent hasParticipant robotA` |
| `hasStep` | `Itinerary` | `ItineraryStep` | `stepOf` | — | Relates an itinerary to one of its steps; inverse of stepOf. | `itineraryB hasStep stepB1` |
| `hasSubpart` | `Place` | `Place` | — | — | Relates a place to one of its subparts; inverse of subpartOf. | `plant hasSubpart warehouse` |
| `heldByRobot` | `HoldingEpisode` | `Robot` | — | functional | Identifies the robot holding the object during an episode; at most one robot is specified per episode. | `boxHolding heldByRobot robotA` |
| `heldObject` | `HoldingEpisode` | `PhysicalObject` | `hasHoldingEpisodeFor` | functional | Identifies the physical object held during an episode; at most one object is specified per episode. | `boxHolding heldObject workpieceBox` |
| `holdingDuring` | `HoldingEpisode` | `Interval` | — | functional | Identifies the interval during which a holding episode applies; at most one interval is specified per episode. | `boxHolding holdingDuring holdingInterval` |
| `locationOfEntity` | `LocationAssertion` | `Entity` | — | functional | Identifies the entity whose location is described; at most one entity is described by each assertion. | `boxAtWarehouse locationOfEntity workpieceBox` |
| `meets` | `Interval` | `Interval` | `metBy` | — | Relates an interval to one that starts exactly when the first interval ends. | `allenmeetsA meets allenmeetsB` |
| `metBy` | `Interval` | `Interval` | `meets` | — | Relates an interval to one that ends exactly when the first interval starts; inverse of meets. | `allenmeetsB metBy allenmeetsA` |
| `nextStep` | `ItineraryStep` | `ItineraryStep` | `previousStep` | functional | Relates an itinerary step to its immediate successor; at most one successor is specified. It is not transitive. Cycle and route-continuity checks are handled by later SHACL and Python validation. | `stepA1 nextStep stepA2` |
| `occursAt` | `Event` | `Place` | — | — | Relates an event to the place where it occurs. | `inspectionAction occursAt warehouse` |
| `overlappedBy` | `Interval` | `Interval` | `overlaps` | — | Relates an interval that starts during and ends after another interval; inverse of overlaps. | `allenoverlappedByA overlappedBy allenoverlappedByB` |
| `overlaps` | `Interval` | `Interval` | `overlappedBy` | — | Relates an interval that starts before and ends during another interval. | `allenoverlappedByB overlaps allenoverlappedByA` |
| `participantIn` | `Agent` | `Event` | — | — | Relates an agent to an event in which it participates; inverse of hasParticipant. | `robotB participantIn moveEventB` |
| `pickedObject` | `PickEvent` | `PhysicalObject` | — | functional | Identifies the physical object picked by a pick event; at most one object is specified per event. | `pickEventA pickedObject workpieceBox` |
| `placeRegion` | `Place` | `SpatialRegion` | `regionOfPlace` | — | Associates a place with a spatial region used for qualitative spatial reasoning. | `plant placeRegion plantRegion` |
| `previousStep` | `ItineraryStep` | `ItineraryStep` | — | functional | Relates an itinerary step to its immediate predecessor; at most one predecessor is specified. It is the inverse of nextStep. | `stepA3 previousStep stepA2` |
| `realizedByAction` | `Function` | `Action` | — | — | Relates a function to an action that realizes it; inverse of realizesFunction. | `moveFunction realizedByAction moveEventA` |
| `realizesFunction` | `Action` | `Function` | `realizedByAction` | — | Relates an action to the function whose triggering it realizes. | `releaseEventA realizesFunction clampingFunction` |
| `regionOfPlace` | `SpatialRegion` | `Place` | — | — | Identifies a place associated with a spatial region; inverse of placeRegion. | `plantRegion regionOfPlace plant` |
| `regionOfSegment` | `SpatialRegion` | `RouteSegment` | — | — | Identifies a route segment associated with a spatial region; inverse of segmentRegion. | `loadingRegion regionOfSegment segmentB1` |
| `releasedObject` | `ReleaseEvent` | `PhysicalObject` | — | functional | Identifies the physical object released by a release event; at most one object is specified per event. | `releaseEventA releasedObject workpieceBox` |
| `segmentOfStep` | `RouteSegment` | `ItineraryStep` | — | functional | Identifies the itinerary step associated with a route segment; at most one step is specified per segment. | `segmentA1 segmentOfStep stepA1` |
| `segmentRegion` | `RouteSegment` | `SpatialRegion` | `regionOfSegment` | — | Associates a route segment with its qualitative spatial region. | `segmentA1 segmentRegion warehouseRegion` |
| `startedBy` | `Interval` | `Interval` | `starts` | — | Relates an interval to a shorter interval with the same beginning; inverse of starts. | `allenstartedByA startedBy allenstartedByB` |
| `starts` | `Interval` | `Interval` | `startedBy` | — | Relates an interval to a longer interval with the same beginning. | `allenstartedByB starts allenstartedByA` |
| `stepAtPlace` | `ItineraryStep` | `Place` | — | functional | Identifies the place visited or traversed during an itinerary step; at most one place is specified per step. | `stepA1 stepAtPlace warehouse` |
| `stepDuring` | `ItineraryStep` | `Interval` | — | functional | Identifies the temporal interval associated with an itinerary step; at most one interval is specified per step. Coherent temporal ordering is checked later. | `stepA1 stepDuring stepA1Interval` |
| `stepHasSegment` | `ItineraryStep` | `RouteSegment` | `segmentOfStep` | — | Associates an itinerary step with a route segment for spatial comparison; inverse of segmentOfStep. | `stepA1 stepHasSegment segmentA1` |
| `stepOf` | `ItineraryStep` | `Itinerary` | — | functional | Identifies the itinerary to which a step belongs; at most one itinerary is specified per step. Validation will require every step to belong to exactly one itinerary. | `stepA1 stepOf itineraryA` |
| `subpartOf` | `Place` | `Place` | `hasSubpart` | transitive | Relates a place to a larger place of which it is a subpart. | `warehouse subpartOf plant` |
| `toPlace` | `MoveEvent` | `Place` | — | functional | Relates a move event to its destination place; at most one destination is allowed. | `moveEventB toPlace stagingArea` |
| `triggeredBySystem` | `Action` | `System` | `triggersAction` | — | Relates an action to the system whose function trigger produced it; this is distinct from the agent performing the action. | `releaseEventA triggeredBySystem robotA` |
| `triggersAction` | `System` | `Action` | — | — | Relates a system to an action produced by triggering one of its functions; inverse of triggeredBySystem. | `robotA triggersAction moveEventA` |
| `validDuring` | `LocationAssertion` | `Interval` | — | functional | Identifies the interval covered by a location assertion; at most one interval is specified per assertion. | `boxAtWarehouse validDuring boxAtWarehouseInterval` |

## Reading the reference

- Domain and range axioms describe OWL typing implications; they are
  not closed-world validation constraints.
- An inverse listed here is an OWL inverse axiom. The example graph
  asserts inverse pairs explicitly where needed for its coverage check.
- `owl:FunctionalProperty` does not mean that an RDF graph with two
  values is syntactically rejected; SHACL/Python perform closed-world
  validation where required.
- Allen/RCC8 composition and relation-network consistency are
  implemented by Python, not by these OWL property declarations.
