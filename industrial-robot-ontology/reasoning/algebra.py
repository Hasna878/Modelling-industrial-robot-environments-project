"""Shared relation-algebra data structures."""

from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class RelationAlgebra:
    """A finite qualitative relation algebra over named base relations."""

    name: str
    relations: tuple[str, ...]
    inverse: Mapping[str, str]
    composition: Mapping[tuple[str, str], frozenset[str]]
    equality: str

    def converse(self, relation: str) -> str:
        try:
            return self.inverse[relation]
        except KeyError as exc:
            raise ValueError(f"Unknown {self.name} relation: {relation}") from exc

    def converse_set(self, relations: frozenset[str] | set[str]) -> frozenset[str]:
        return frozenset(self.converse(relation) for relation in relations)

    def compose_sets(
        self,
        left: frozenset[str] | set[str],
        right: frozenset[str] | set[str],
    ) -> frozenset[str]:
        """Return the union of all base-relation compositions."""
        result: set[str] = set()
        for relation_left in left:
            for relation_right in right:
                result.update(self.composition[(relation_left, relation_right)])
        return frozenset(result)

    def validate(self) -> None:
        relation_set = set(self.relations)
        if len(relation_set) != len(self.relations):
            raise ValueError(f"{self.name}: duplicate base relation")
        if self.equality not in relation_set:
            raise ValueError(f"{self.name}: equality relation is not a base relation")
        if set(self.inverse) != relation_set:
            raise ValueError(f"{self.name}: inverse map does not cover the base relations")
        for relation, inverse in self.inverse.items():
            if inverse not in relation_set or self.inverse.get(inverse) != relation:
                raise ValueError(f"{self.name}: inverse map is not involutive at {relation}")
        expected_pairs = {(left, right) for left in self.relations for right in self.relations}
        if set(self.composition) != expected_pairs:
            raise ValueError(f"{self.name}: composition table must contain every ordered pair")
        for pair, outcomes in self.composition.items():
            if not outcomes or not outcomes <= relation_set:
                raise ValueError(f"{self.name}: invalid composition result for {pair}")
        for (left, right), outcomes in self.composition.items():
            converse_pair = (self.inverse[right], self.inverse[left])
            expected = frozenset(self.inverse[value] for value in outcomes)
            if self.composition[converse_pair] != expected:
                raise ValueError(
                    f"{self.name}: composition violates converse consistency at {(left, right)}"
                )
        equality = self.equality
        for relation in self.relations:
            if self.composition[(relation, equality)] != frozenset({relation}):
                raise ValueError(f"{self.name}: equality is not a right identity for {relation}")
            if self.composition[(equality, relation)] != frozenset({relation}):
                raise ValueError(f"{self.name}: equality is not a left identity for {relation}")

