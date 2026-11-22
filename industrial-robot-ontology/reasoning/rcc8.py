"""RCC8 algebra using the published Randell-Cui-Cohn composition table."""

from .algebra import RelationAlgebra


RCC8_RELATIONS = ("DC", "EC", "PO", "TPP", "NTPP", "TPPi", "NTPPi", "EQ")

RCC8_INVERSE = {
    "DC": "DC",
    "EC": "EC",
    "PO": "PO",
    "TPP": "TPPi",
    "NTPP": "NTPPi",
    "TPPi": "TPP",
    "NTPPi": "NTPP",
    "EQ": "EQ",
}

_U = frozenset(RCC8_RELATIONS)
_RCC8_ROWS = {
    "DC": (
        _U,
        frozenset({"DC", "EC", "PO", "TPP", "NTPP"}),
        frozenset({"DC", "EC", "PO", "TPP", "NTPP"}),
        frozenset({"DC", "EC", "PO", "TPP", "NTPP"}),
        frozenset({"DC", "EC", "PO", "TPP", "NTPP"}),
        frozenset({"DC"}),
        frozenset({"DC"}),
        frozenset({"DC"}),
    ),
    "EC": (
        frozenset({"DC", "EC", "PO", "TPPi", "NTPPi"}),
        frozenset({"DC", "EC", "PO", "EQ", "TPP", "TPPi"}),
        frozenset({"DC", "EC", "PO", "TPP", "NTPP"}),
        frozenset({"EC", "PO", "TPP", "NTPP"}),
        frozenset({"PO", "TPP", "NTPP"}),
        frozenset({"DC", "EC"}),
        frozenset({"DC"}),
        frozenset({"EC"}),
    ),
    "PO": (
        frozenset({"DC", "EC", "PO", "TPPi", "NTPPi"}),
        frozenset({"DC", "EC", "PO", "TPPi", "NTPPi"}),
        _U,
        frozenset({"PO", "TPP", "NTPP"}),
        frozenset({"PO", "TPP", "NTPP"}),
        frozenset({"DC", "EC", "PO", "TPPi", "NTPPi"}),
        frozenset({"DC", "EC", "PO", "TPPi", "NTPPi"}),
        frozenset({"PO"}),
    ),
    "TPP": (
        frozenset({"DC"}),
        frozenset({"DC", "EC"}),
        frozenset({"DC", "EC", "PO", "TPP", "NTPP"}),
        frozenset({"TPP", "NTPP"}),
        frozenset({"NTPP"}),
        frozenset({"DC", "EC", "PO", "EQ", "TPP", "TPPi"}),
        frozenset({"DC", "EC", "PO", "TPPi", "NTPPi"}),
        frozenset({"TPP"}),
    ),
    "NTPP": (
        frozenset({"DC"}),
        frozenset({"DC"}),
        frozenset({"DC", "EC", "PO", "TPP", "NTPP"}),
        frozenset({"NTPP"}),
        frozenset({"NTPP"}),
        frozenset({"DC", "EC", "PO", "TPP", "NTPP"}),
        _U,
        frozenset({"NTPP"}),
    ),
    "TPPi": (
        frozenset({"DC", "EC", "PO", "TPPi", "NTPPi"}),
        frozenset({"EC", "PO", "TPPi", "NTPPi"}),
        frozenset({"PO", "TPPi", "NTPPi"}),
        frozenset({"PO", "EQ", "TPP", "TPPi"}),
        frozenset({"PO", "TPP", "NTPP"}),
        frozenset({"TPPi", "NTPPi"}),
        frozenset({"NTPPi"}),
        frozenset({"TPPi"}),
    ),
    "NTPPi": (
        frozenset({"DC", "EC", "PO", "TPPi", "NTPPi"}),
        frozenset({"PO", "TPPi", "NTPPi"}),
        frozenset({"PO", "TPPi", "NTPPi"}),
        frozenset({"PO", "TPPi", "NTPPi"}),
        frozenset({"PO", "EQ", "TPP", "NTPP", "TPPi", "NTPPi"}),
        frozenset({"NTPPi"}),
        frozenset({"NTPPi"}),
        frozenset({"NTPPi"}),
    ),
    "EQ": tuple(frozenset({relation}) for relation in RCC8_RELATIONS),
}

RCC8_COMPOSITION = {
    (left, right): outcomes
    for left, row in _RCC8_ROWS.items()
    for right, outcomes in zip(RCC8_RELATIONS, row, strict=True)
}

RCC8 = RelationAlgebra(
    name="RCC8",
    relations=RCC8_RELATIONS,
    inverse=RCC8_INVERSE,
    composition=RCC8_COMPOSITION,
    equality="EQ",
)
RCC8.validate()
