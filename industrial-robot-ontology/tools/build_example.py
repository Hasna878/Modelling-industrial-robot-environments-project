"""Build the static, vocabulary-covering example RDF graph.

Run from the project root with ``python tools/build_example.py``.  The emitted
Turtle file is the deliverable; this small script keeps the demonstration
scenario and its explicit vocabulary-coverage witnesses reproducible.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from rdflib import Graph, Literal, Namespace, RDF, RDFS, OWL, URIRef
from rdflib.namespace import XSD


ROOT = Path(__file__).resolve().parents[1]
IRO = Namespace("https://example.org/industrial-robot-ontology#")
TIME = Namespace("http://www.w3.org/2006/time#")
BASE = datetime(2025, 4, 15, 8, 0, tzinfo=timezone.utc)
g = Graph()
g.bind("iro", IRO)
g.bind("time", TIME)
g.bind("rdf", RDF)
g.bind("rdfs", RDFS)
g.bind("xsd", XSD)


def typ(node: URIRef, *classes: str) -> URIRef:
    for cls in classes:
        g.add((node, RDF.type, IRO[cls]))
    return node


def rel(subject: URIRef, prop: str, obj: URIRef) -> None:
    g.add((subject, IRO[prop], obj))


def point(name: str, minute: int) -> URIRef:
    node = IRO[name]
    typ(node, "Timepoint")
    dt = (BASE + timedelta(minutes=minute)).isoformat().replace("+00:00", "Z")
    g.add((node, TIME.inXSDDateTimeStamp, Literal(dt, datatype=XSD.dateTimeStamp)))
    return node


def interval(name: str, start: int, end: int) -> URIRef:
    node = IRO[name]
    typ(node, "Interval")
    rel(node, "hasBeginning", point(name + "Begin", start))
    rel(node, "hasEnd", point(name + "End", end))
    return node


# Industrial line, systems, connection points, and one physically connected
# downstream machine pair.
robot_a = typ(IRO.robotA, "Robot", "Machine", "System", "PhysicalObject", "Agent", "Entity")
robot_b = typ(IRO.robotB, "Robot", "Machine", "System", "PhysicalObject", "Agent", "Entity")
feeder = typ(IRO.feeder, "Machine", "System", "PhysicalObject", "Entity")
assembler = typ(IRO.assembler, "Machine", "System", "PhysicalObject", "Entity")
clamp = typ(IRO.clampTool, "Tool", "System", "PhysicalObject", "Entity")
wire = typ(IRO.powerCable, "Connection", "PhysicalObject", "Entity")
feed_out = typ(IRO.feederOutput, "ConnectionPoint", "Entity")
assembly_in = typ(IRO.assemblerInput, "ConnectionPoint", "Entity")
assembly_out = typ(IRO.assemblerOutput, "ConnectionPoint", "Entity")
rel(feeder, "hasOutput", feed_out)
rel(feed_out, "connectionPointOf", feeder)
rel(feeder, "hasConnectionPoint", feed_out)
rel(assembler, "hasInput", assembly_in)
rel(assembly_in, "connectionPointOf", assembler)
rel(assembler, "hasConnectionPoint", assembly_in)
rel(assembler, "hasOutput", assembly_out)
rel(assembly_out, "connectionPointOf", assembler)
rel(assembler, "hasConnectionPoint", assembly_out)
rel(assembler, "directlyDownstreamOf", feeder)
rel(feeder, "hasDirectUpstream", assembler)
rel(wire, "connectionPointA", feed_out)
rel(wire, "connectionPointB", assembly_in)

pick_fn = typ(IRO.pickFunction, "Function", "Entity")
move_fn = typ(IRO.moveFunction, "Function", "Entity")
clamp_fn = typ(IRO.clampingFunction, "Function", "Entity")
for system, fn in ((robot_a, pick_fn), (robot_a, move_fn), (clamp, clamp_fn)):
    rel(system, "hasFunction", fn)
    rel(fn, "functionOf", system)
rel(robot_a, "hasFunction", clamp_fn)
rel(clamp_fn, "functionOf", robot_a)

typ(IRO.pickEventA, "PickEvent", "Action", "Event", "Entity")
typ(IRO.moveEventA, "MoveEvent", "Action", "Event", "Entity")
typ(IRO.moveEventB, "MoveEvent", "Action", "Event", "Entity")
typ(IRO.releaseEventA, "ReleaseEvent", "Action", "Event", "Entity")
typ(IRO.inspectionEvent, "Event", "Entity")
typ(IRO.inspectionAction, "Action", "Event", "Entity")

# Places include a warehouse and logistics platform with spatial regions.
warehouse = typ(IRO.warehouse, "Warehouse", "Place", "Entity")
loading = typ(IRO.loadingBay, "LogisticsPlatform", "Place", "Entity")
corridor = typ(IRO.sharedCorridor, "Place", "Entity")
packaging = typ(IRO.packagingCell, "Place", "Entity")
staging = typ(IRO.stagingArea, "Place", "Entity")
plant = typ(IRO.plant, "Place", "Entity")
rel(warehouse, "subpartOf", plant)
rel(plant, "hasSubpart", warehouse)
for place, reg in ((warehouse, "warehouseRegion"), (loading, "loadingRegion"),
                   (corridor, "sharedRouteRegion"), (packaging, "packagingRegion"),
                   (staging, "stagingRegion"), (plant, "plantRegion")):
    region = typ(IRO[reg], "SpatialRegion", "Entity")
    rel(place, "placeRegion", region)
    rel(region, "regionOfPlace", place)

# Qualitative shared corridor and separated destinations.
shared_a = IRO.sharedRouteRegion
shared_b = typ(IRO.sharedRouteRegionB, "SpatialRegion", "Entity")
rel(shared_a, "PO", shared_b)
rel(IRO.warehouseRegion, "DC", IRO.stagingRegion)

# Physical item and tool availability episodes, all using half-open intervals.
box = typ(IRO.workpieceBox, "PhysicalObject", "Entity")
rel(clamp, "hasAvailabilityEpisode", IRO.clampAvailable)
rel(IRO.clampAvailable, "availabilityOfObject", clamp)
rel(IRO.clampAvailable, "availableAt", warehouse)
rel(IRO.clampAvailable, "availableDuring", interval("clampAvailabilityInterval", 0, 180))
rel(box, "hasAvailabilityEpisode", IRO.boxAvailableBeforePick)
rel(IRO.boxAvailableBeforePick, "availabilityOfObject", box)
rel(IRO.boxAvailableBeforePick, "availableAt", warehouse)
rel(IRO.boxAvailableBeforePick, "availableDuring", interval("boxAvailabilityInterval", 0, 120))

# Pick -> move -> release timeline, with a coherent object holding episode.
pick_time = point("pickTime", 120)
move_a_i = interval("moveAInterval", 120, 126)
release_time = point("releaseTime", 126)
post_release = interval("postReleaseAvailabilityInterval", 126, 180)
rel(IRO.pickEventA, "atTimepoint", pick_time)
rel(IRO.pickEventA, "pickedObject", box)
rel(IRO.pickEventA, "hasActor", robot_a)
rel(robot_a, "actorIn", IRO.pickEventA)
rel(IRO.pickEventA, "hasParticipant", robot_a)
rel(robot_a, "participantIn", IRO.pickEventA)
rel(IRO.pickEventA, "occursAt", warehouse)
rel(IRO.pickEventA, "triggeredBySystem", robot_a)
rel(robot_a, "triggersAction", IRO.pickEventA)
rel(IRO.pickEventA, "realizesFunction", pick_fn)
rel(pick_fn, "realizedByAction", IRO.pickEventA)
rel(IRO.pickEventA, "alongItinerary", IRO.itineraryA)
rel(IRO.itineraryA, "hasAction", IRO.pickEventA)

rel(IRO.moveEventA, "hasActor", robot_a)
rel(robot_a, "actorIn", IRO.moveEventA)
rel(IRO.moveEventA, "hasParticipant", robot_a)
rel(robot_a, "participantIn", IRO.moveEventA)
rel(IRO.moveEventA, "fromPlace", warehouse)
rel(IRO.moveEventA, "toPlace", packaging)
rel(IRO.moveEventA, "occursAt", packaging)
rel(IRO.moveEventA, "duringInterval", move_a_i)
rel(IRO.moveEventA, "triggeredBySystem", robot_a)
rel(robot_a, "triggersAction", IRO.moveEventA)
rel(IRO.moveEventA, "realizesFunction", move_fn)
rel(move_fn, "realizedByAction", IRO.moveEventA)
rel(IRO.moveEventA, "alongItinerary", IRO.itineraryA)
rel(IRO.itineraryA, "hasAction", IRO.moveEventA)
rel(IRO.itineraryA, "forMove", IRO.moveEventA)
rel(IRO.moveEventA, "hasItinerary", IRO.itineraryA)

rel(IRO.releaseEventA, "atTimepoint", release_time)
rel(IRO.releaseEventA, "releasedObject", box)
rel(IRO.releaseEventA, "hasActor", robot_a)
rel(robot_a, "actorIn", IRO.releaseEventA)
rel(IRO.releaseEventA, "hasParticipant", robot_a)
rel(robot_a, "participantIn", IRO.releaseEventA)
rel(IRO.releaseEventA, "occursAt", packaging)
rel(IRO.releaseEventA, "triggeredBySystem", robot_a)
rel(robot_a, "triggersAction", IRO.releaseEventA)
rel(IRO.releaseEventA, "realizesFunction", clamp_fn)
rel(clamp_fn, "realizedByAction", IRO.releaseEventA)
rel(IRO.releaseEventA, "duringInterval", interval("releaseEventInterval", 126, 127))
rel(IRO.moveEventA, "hasParticipant", robot_a)

# A preceding point-timed inspection makes Q3 cover punctual events.
inspection_i = interval("inspectionInterval", 114, 117)
rel(IRO.inspectionEvent, "duringInterval", inspection_i)
rel(IRO.inspectionEvent, "occursAt", warehouse)
rel(IRO.inspectionEvent, "hasParticipant", robot_a)
rel(robot_a, "participantIn", IRO.inspectionEvent)
rel(inspection_i, "before", move_a_i)
rel(IRO.inspectionEvent, "atTimepoint", point("inspectionPoint", 117))
rel(IRO.inspectionAction, "atTimepoint", point("inspectionActionPoint", 118))
rel(IRO.inspectionAction, "occursAt", warehouse)
rel(IRO.inspectionAction, "hasActor", robot_a)
rel(robot_a, "actorIn", IRO.inspectionAction)

holding_i = interval("holdingInterval", 120, 126)
typ(IRO.boxHolding, "HoldingEpisode", "Entity")
rel(robot_a, "hasHoldingEpisode", IRO.boxHolding)
rel(IRO.boxHolding, "heldByRobot", robot_a)
rel(IRO.boxHolding, "heldObject", box)
rel(box, "hasHoldingEpisodeFor", IRO.boxHolding)
rel(IRO.boxHolding, "holdingDuring", holding_i)
rel(IRO.boxHolding, "heldObject", box)
rel(box, "hasAvailabilityEpisode", IRO.boxAvailableAfterRelease)
rel(IRO.boxAvailableAfterRelease, "availabilityOfObject", box)
rel(IRO.boxAvailableAfterRelease, "availableAt", packaging)
rel(IRO.boxAvailableAfterRelease, "availableDuring", post_release)
for availability in (IRO.clampAvailable, IRO.boxAvailableBeforePick, IRO.boxAvailableAfterRelease):
    typ(availability, "AvailabilityEpisode", "Entity")

# Location assertions use explicit inverse triples. The robot is at the move
# origin at the beginning and at the destination at its end; occupancy in
# between is represented by step places, not asserted as constant destination.
def location(name: str, entity: URIRef, place: URIRef, start: int, end: int) -> None:
    loc, iv = IRO[name], interval(name + "Interval", start, end)
    typ(loc, "LocationAssertion", "Entity")
    if entity in (robot_a, robot_b):
        typ(loc, "RobotLocation")
    rel(entity, "hasLocationAssertion", loc)
    rel(loc, "locationOfEntity", entity)
    rel(loc, "atPlace", place)
    rel(loc, "validDuring", iv)

location("robotAAtWarehouse", robot_a, warehouse, 0, 121)
location("robotAAtSharedCorridor", robot_a, corridor, 122, 124)
location("robotAAtPackaging", robot_a, packaging, 126, 180)
location("robotBAtLoading", robot_b, loading, 120, 122)
location("robotBAtSharedCorridor", robot_b, corridor, 122, 124)
location("robotBAtStaging", robot_b, staging, 125, 180)
location("boxAtWarehouse", box, warehouse, 0, 120)

# Robot B's independent movement supplies a second full example itinerary.
move_b_i = interval("moveBInterval", 121, 125)
rel(IRO.moveEventB, "hasActor", robot_b)
rel(robot_b, "actorIn", IRO.moveEventB)
rel(IRO.moveEventB, "hasParticipant", robot_b)
rel(robot_b, "participantIn", IRO.moveEventB)
rel(IRO.moveEventB, "fromPlace", loading)
rel(IRO.moveEventB, "toPlace", staging)
rel(IRO.moveEventB, "occursAt", staging)
rel(IRO.moveEventB, "duringInterval", move_b_i)
rel(IRO.itineraryB, "forMove", IRO.moveEventB)
rel(IRO.moveEventB, "hasItinerary", IRO.itineraryB)

# Two three-step routes share a corridor segment and interval [122,124),
# producing a potential, not predicted, collision-risk assessment.
def make_route(label: str, robot: URIRef, move: URIRef, items: list[tuple[str, int, int, str]]) -> None:
    itin = IRO["itinerary" + label]
    typ(itin, "Itinerary", "Entity")
    rel(itin, "followedBy", robot)
    rel(robot, "followsItinerary", itin)
    rel(itin, "forMove", move)
    rel(move, "hasItinerary", itin)
    steps = []
    for idx, (place_name, start, end, region_name) in enumerate(items, 1):
        step = IRO[f"step{label}{idx}"]
        seg = IRO[f"segment{label}{idx}"]
        place = IRO[place_name]
        iv = interval(f"step{label}{idx}Interval", start, end)
        region = IRO[region_name]
        typ(step, "ItineraryStep", "Entity")
        typ(seg, "RouteSegment", "Entity")
        rel(itin, "hasStep", step)
        rel(step, "stepOf", itin)
        rel(step, "stepAtPlace", place)
        rel(step, "stepDuring", iv)
        rel(step, "stepHasSegment", seg)
        rel(seg, "segmentOfStep", step)
        rel(seg, "segmentRegion", region)
        rel(region, "regionOfSegment", seg)
        steps.append(step)
    for left, right in zip(steps, steps[1:]):
        rel(left, "nextStep", right)
        rel(right, "previousStep", left)

make_route("A", robot_a, IRO.moveEventA, [
    ("warehouse", 120, 122, "warehouseRegion"),
    ("sharedCorridor", 122, 124, "sharedRouteRegion"),
    ("packagingCell", 124, 126, "packagingRegion"),
])
make_route("B", robot_b, IRO.moveEventB, [
    ("loadingBay", 121, 122, "loadingRegion"),
    ("sharedCorridor", 122, 124, "sharedRouteRegionB"),
    ("stagingArea", 124, 125, "stagingRegion"),
])

# Relation-algebra demonstration pairs. Each Allen relation is asserted once
# over endpoint patterns that realize that relation. Pairs are disconnected
# from each other to prevent unrelated composition constraints.
allen_cases = {
    "before": (0, 4, 5, 9), "after": (5, 9, 0, 4),
    "meets": (0, 4, 4, 9), "metBy": (4, 9, 0, 4),
    "overlaps": (0, 6, 4, 9), "overlappedBy": (4, 9, 0, 6),
    "starts": (0, 4, 0, 9), "startedBy": (0, 9, 0, 4),
    "during": (2, 7, 0, 9), "contains": (0, 9, 2, 7),
    "finishes": (5, 9, 0, 9), "finishedBy": (0, 9, 5, 9),
    "equalsInterval": (0, 9, 0, 9),
}
for relation, (s1, e1, s2, e2) in allen_cases.items():
    a = interval("allen" + relation + "A", 200 + s1, 200 + e1)
    b = interval("allen" + relation + "B", 200 + s2, 200 + e2)
    rel(a, relation, b)

# RCC8 property coverage uses named regions; place/route regions above are
# associated separately, while these witnesses avoid implying geometry.
rcc8_cases = {"DC", "EC", "PO", "EQ", "TPP", "TPPi", "NTPP", "NTPPi"}
for idx, relation in enumerate(sorted(rcc8_cases)):
    a = typ(IRO["rcc8" + relation + "A"], "SpatialRegion", "Entity")
    b = typ(IRO["rcc8" + relation + "B"], "SpatialRegion", "Entity")
    rel(a, relation, b)

# Remaining explicitly typed domain/range witnesses for ontology vocabulary
# are added below only when the main scenario has not already used a property.
# These neutral named examples satisfy the requested coverage check without
# depending on RDFS/OWL entailment.
ont = Graph()
for path in sorted((ROOT / "ontology").glob("*.ttl")):
    ont.parse(path, format="turtle")
classes = sorted(set(ont.subjects(RDF.type, OWL.Class)), key=str)
object_properties = sorted(set(ont.subjects(RDF.type, OWL.ObjectProperty)), key=str)
for cls in classes:
    if not any(g.triples((None, RDF.type, cls))):
        name = str(cls).split("#")[-1]
        typ(IRO["coverage" + name], name, "Entity")
for prop in object_properties:
    if any(g.triples((None, prop, None))):
        continue
    domains = list(ont.objects(prop, RDFS.domain))
    ranges = list(ont.objects(prop, RDFS.range))
    if not domains or not ranges:
        raise RuntimeError(f"No domain/range for uncovered property {prop}")
    dname, rname = str(domains[0]).split("#")[-1], str(ranges[0]).split("#")[-1]
    subject, obj = IRO["coverage" + dname], IRO["coverage" + rname]
    typ(subject, dname, "Entity")
    typ(obj, rname, "Entity")
    rel(subject, str(prop).split("#")[-1], obj)

# Add explicit inverse-property witnesses for every declared inverse pair.
for prop in object_properties:
    inverse = next(iter(ont.objects(prop, OWL.inverseOf)), None)
    if inverse is None:
        continue
    for s, o in list(g.subject_objects(prop)):
        if (o, inverse, s) not in g:
            g.add((o, inverse, s))

out = ROOT / "data" / "example.ttl"
out.parent.mkdir(parents=True, exist_ok=True)
g.serialize(destination=out, format="turtle")
print(f"Wrote {out.relative_to(ROOT)} with {len(g)} explicit triples")
