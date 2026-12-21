"""The cells of a verb paradigm: every combination of person, number and tense.

A cell is one meaning a verb form can carry, such as "we walked", which is
(1, pl, past). The study teaches some cells and holds others out, so the cell
is the unit the whole experiment counts in.
"""

from __future__ import annotations

from itertools import product
from typing import NamedTuple

FEATURES: dict[str, tuple[str, ...]] = {
    "person": ("1", "2", "3"),
    "number": ("sg", "pl"),
    "tense": ("present", "past"),
}

# Values a language may leave unsaid: "dak-mi" is singular and present
# without a suffix for either.
UNMARKED = frozenset({"sg", "present"})


class Cell(NamedTuple):
    """A tuple, so it can be a dict key: a paradigm maps cells to forms."""

    person: str
    number: str
    tense: str


def all_cells() -> list[Cell]:
    """All 12 cells, person changing slowest."""
    return [Cell(*values) for values in product(*FEATURES.values())]
