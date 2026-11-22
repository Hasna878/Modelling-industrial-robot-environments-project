"""Allen interval algebra and exhaustive composition-table derivation."""

from itertools import product

from .algebra import RelationAlgebra


ALLEN_RELATIONS = (
    "before",
    "after",
    "meets",
    "metBy",
    "overlaps",
    "overlappedBy",
    "starts",
    "startedBy",
    "during",
    "contains",
    "finishes",
    "finishedBy",
    "equalsInterval",
)

ALLEN_INVERSE = {
    "before": "after",
    "after": "before",
    "meets": "metBy",
    "metBy": "meets",
    "overlaps": "overlappedBy",
    "overlappedBy": "overlaps",
    "starts": "startedBy",
    "startedBy": "starts",
    "during": "contains",
    "contains": "during",
    "finishes": "finishedBy",
    "finishedBy": "finishes",
    "equalsInterval": "equalsInterval",
}


def classify_intervals(start_a: int, end_a: int, start_b: int, end_b: int) -> str:
    """Classify two valid intervals from their ordered endpoint values."""
    if not start_a < end_a or not start_b < end_b:
        raise ValueError("Allen intervals must have a beginning strictly before their end")

    if end_a < start_b:
        return "before"
    if end_b < start_a:
        return "after"
    if end_a == start_b:
        return "meets"
    if end_b == start_a:
        return "metBy"
    if start_a == start_b and end_a == end_b:
        return "equalsInterval"
    if start_a == start_b:
        return "starts" if end_a < end_b else "startedBy"
    if end_a == end_b:
        return "finishes" if start_a > start_b else "finishedBy"
    if start_a < start_b < end_a < end_b:
        return "overlaps"
    if start_b < start_a < end_b < end_a:
        return "overlappedBy"
    if start_b < start_a and end_a < end_b:
        return "during"
    if start_a < start_b and end_b < end_a:
        return "contains"
    raise AssertionError("Valid intervals must satisfy exactly one Allen base relation")


def derive_allen_composition() -> dict[tuple[str, str], frozenset[str]]:
    """Derive all 169 cells from all weak endpoint orderings of three intervals.

    Six endpoints have at most six distinct equivalence classes. Assigning each
    endpoint one of ranks 0..5 therefore enumerates every possible strict/equal
    ordering, including all endpoint ties. Invalid zero/negative length
    intervals are excluded.
    """
    table: dict[tuple[str, str], set[str]] = {
        (left, right): set() for left in ALLEN_RELATIONS for right in ALLEN_RELATIONS
    }
    for values in product(range(6), repeat=6):
        start_a, end_a, start_b, end_b, start_c, end_c = values
        if not (start_a < end_a and start_b < end_b and start_c < end_c):
            continue
        relation_ab = classify_intervals(start_a, end_a, start_b, end_b)
        relation_bc = classify_intervals(start_b, end_b, start_c, end_c)
        relation_ac = classify_intervals(start_a, end_a, start_c, end_c)
        table[(relation_ab, relation_bc)].add(relation_ac)

    result = {pair: frozenset(outcomes) for pair, outcomes in table.items()}
    if any(not outcomes for outcomes in result.values()):
        missing = [pair for pair, outcomes in result.items() if not outcomes]
        raise AssertionError(f"Endpoint enumeration left Allen cells empty: {missing}")
    return result


ALLEN_COMPOSITION = derive_allen_composition()
ALLEN = RelationAlgebra(
    name="Allen interval algebra",
    relations=ALLEN_RELATIONS,
    inverse=ALLEN_INVERSE,
    composition=ALLEN_COMPOSITION,
    equality="equalsInterval",
)
ALLEN.validate()
