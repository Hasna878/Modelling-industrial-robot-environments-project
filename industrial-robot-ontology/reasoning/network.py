"""Path-consistent qualitative relation networks."""

from collections.abc import Hashable, Iterable, Mapping

from .algebra import RelationAlgebra

Pair = tuple[Hashable, Hashable]


class QualitativeNetwork:
    """A complete candidate network for one finite relation algebra.

    Unknown distinct pairs begin with the universal relation. Self-pairs begin
    with the algebra's equality relation. Constraints narrow candidate sets;
    disjunctions remain sets and are never converted into simultaneous facts.
    """

    def __init__(self, algebra: RelationAlgebra, entities: Iterable[Hashable] = ()):
        self.algebra = algebra
        self.entities: list[Hashable] = []
        self._candidates: dict[Pair, frozenset[str]] = {}
        self.asserted: dict[Pair, set[str]] = {}
        self.inconsistent = False
        for entity in entities:
            self.add_entity(entity)

    def add_entity(self, entity: Hashable) -> None:
        if entity in self.entities:
            return
        previous = tuple(self.entities)
        self.entities.append(entity)
        universal = frozenset(self.algebra.relations)
        for other in previous:
            self._candidates[(entity, other)] = universal
            self._candidates[(other, entity)] = universal
        self._candidates[(entity, entity)] = frozenset({self.algebra.equality})

    def candidates(self, left: Hashable, right: Hashable) -> frozenset[str]:
        self._ensure_pair(left, right)
        return self._candidates[(left, right)]

    def _ensure_pair(self, left: Hashable, right: Hashable) -> None:
        self.add_entity(left)
        self.add_entity(right)

    def _restrict_pair(
        self, left: Hashable, right: Hashable, allowed: Iterable[str]
    ) -> bool:
        allowed_set = frozenset(allowed)
        unknown = allowed_set - set(self.algebra.relations)
        if unknown:
            raise ValueError(f"Unknown {self.algebra.name} relation(s): {sorted(unknown)}")

        old_forward = self._candidates[(left, right)]
        new_forward = old_forward & allowed_set
        old_reverse = self._candidates[(right, left)]
        new_reverse = old_reverse & self.algebra.converse_set(new_forward)
        # Keep both directions normalized even when one side was narrowed.
        new_forward &= self.algebra.converse_set(new_reverse)
        changed = new_forward != old_forward or new_reverse != old_reverse
        self._candidates[(left, right)] = new_forward
        self._candidates[(right, left)] = new_reverse
        if not new_forward or not new_reverse:
            self.inconsistent = True
        return changed

    def add_relation(self, left: Hashable, relation: str, right: Hashable) -> None:
        """Assert one base relation, intersecting it with existing knowledge."""
        if relation not in self.algebra.relations:
            raise ValueError(f"Unknown {self.algebra.name} relation: {relation}")
        self._ensure_pair(left, right)
        self.asserted.setdefault((left, right), set()).add(relation)
        self._restrict_pair(left, right, {relation})

    def add_relation_set(
        self, left: Hashable, relations: Iterable[str], right: Hashable
    ) -> None:
        """Constrain a pair to an asserted disjunction of base relations."""
        relation_set = frozenset(relations)
        if not relation_set:
            self._ensure_pair(left, right)
            self._restrict_pair(left, right, set())
            return
        unknown = relation_set - set(self.algebra.relations)
        if unknown:
            raise ValueError(f"Unknown {self.algebra.name} relation(s): {sorted(unknown)}")
        self._ensure_pair(left, right)
        self.asserted.setdefault((left, right), set()).update(relation_set)
        self._restrict_pair(left, right, relation_set)

    def path_consistency(self) -> bool:
        """Apply path consistency to a fixed point; return false if inconsistent.

        This is a local consistency procedure, not a complete decision procedure
        for global consistency in either calculus.
        """
        if self.inconsistent:
            return False
        changed = True
        while changed:
            changed = False
            for left in self.entities:
                for right in self.entities:
                    for middle in self.entities:
                        current = self._candidates[(left, right)]
                        composed = self.algebra.compose_sets(
                            self._candidates[(left, middle)],
                            self._candidates[(middle, right)],
                        )
                        narrowed = current & composed
                        if narrowed != current:
                            self._restrict_pair(left, right, narrowed)
                            changed = True
                            if self.inconsistent:
                                return False
        return True

    def inferred_singletons(self) -> dict[Pair, str]:
        """Return singleton pair relations not directly asserted in that direction."""
        inferred: dict[Pair, str] = {}
        for pair, candidates in self._candidates.items():
            if len(candidates) != 1:
                continue
            relation = next(iter(candidates))
            # A base fact already asserted as a singleton is not an inference.
            # A disjunction narrowed to one possibility is a new conclusion.
            if self.asserted.get(pair) != {relation}:
                inferred[pair] = relation
        return inferred

    def unresolved_candidates(self) -> dict[Pair, frozenset[str]]:
        """Return ambiguous candidate sets for distinct entity pairs."""
        return {
            pair: candidates
            for pair, candidates in self._candidates.items()
            if pair[0] != pair[1] and len(candidates) > 1
        }

    def inferred_triples(self, property_iris: Mapping[str, object]) -> list[tuple[object, object, object]]:
        """Return inferred singleton triples without changing any RDF graph."""
        return [
            (left, property_iris[relation], right)
            for (left, right), relation in self.inferred_singletons().items()
        ]
