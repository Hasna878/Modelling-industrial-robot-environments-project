# Qualitative relation reasoning

The `reasoning/` package implements Allen interval algebra and RCC8 as finite
relation algebras. It consumes asserted relation predicates from RDFLib graphs;
it does not modify a source graph. The temporal and spatial networks are built
separately. Only explicitly typed `Interval` / `SpatialRegion` individuals and
subjects or objects of the corresponding relation predicates enter each network.
Unrelated individuals are not assumed to belong to either domain.

## Composition tables and verification

Allen's 13 relations and inverse pairs follow the interval definitions in
Allen's interval calculus (J. F. Allen, “Maintaining Knowledge about Temporal
Intervals,” *Communications of the ACM* 26(11), 1983; an accessible teaching
reference is <https://www.emse.fr/~zimmermann/Teaching/KRR/allen.html>). The
implementation derives every one of the 169 weak-composition entries by
exhaustively enumerating all weak orderings of six endpoints for three valid,
nonempty intervals. The test suite independently classifies endpoint orderings
and compares all cells; it does not use the generated table as its oracle.

The 64 RCC8 entries are transcribed from the published RCC8 composition table
in Renz and Nebel, “On the Complexity of Qualitative Spatial Reasoning: A
Maximal Tractable Fragment of the Region Connection Calculus,” IJCAI 1997,
Table 1, <https://gki.informatik.uni-freiburg.de/papers/renz-nebel-ijcai97.pdf>.
That table defines each row/column entry as the possible relation between the
first and third regions; unions are retained as sets. The representation was
checked against the table's `DR={DC,EC}`, `PP={TPP,NTPP}`, and
`PPi={TPPi,NTPPi}` abbreviations, published nontrivial cells, identity cells,
and converse consistency. RCC8 tests check every table cell exists and validate
representative disjunctive cells. They do not claim to derive RCC8 from a finite
sample of geometric shapes.

## Network algorithm

Each ordered entity pair stores a set of possible base relations. Unknown
distinct pairs start with the universal relation; self-pairs for entities that
enter the relevant network start with equality. Adding a relation intersects
the candidates and narrows the converse pair using the inverse mapping. Empty
sets indicate a contradiction. Path consistency repeatedly enforces
`R(x,z) := R(x,z) ∩ (R(x,y) ∘ R(y,z))` for every triple until no set changes.
Composition over disjunctions is the union of all base-relation compositions,
so ambiguity remains a candidate set rather than being serialized as several
simultaneously asserted RDF facts.

`inferred_singletons()` exposes singleton candidates not asserted in that
direction, and `inferred_triples()` converts those results to RDF triples
without inserting them. A caller can choose whether and where to persist them.

## Assumptions and limitations

Intervals are valid only when their beginning is strictly earlier than their
end. The relation network handles qualitative relations; it does not derive
relations from timestamp datatype values or geometric coordinates. RCC8
composition is a sound weak-composition table for the RCC models described in
the cited source. Path consistency detects local contradictions and prunes
candidate sets, but it is not a complete global-consistency decision procedure
for arbitrary Allen or RCC8 networks. In particular, general RCC8 network
consistency is NP-complete. No missing spatial assertion is interpreted as
`DC`, and this package does not implement robot history, itinerary, or collision
reasoning.

Run the automated tests from this directory with:

```powershell
..\.venv\Scripts\python.exe -m unittest tests.test_qualitative_reasoning -v
```

