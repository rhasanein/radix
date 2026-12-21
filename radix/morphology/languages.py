"""A language spells every cell as a verb stem plus suffixes.

Each language splits the features into groups, and every group becomes one
suffix, picked by the values of the features in it:

    agglutinative   (person) (number) (tense)   dak-mi-ka-tu
    in between      (person) (number, tense)    dak-mi-ro
    fusional        (person, number, tense)     dak-li

The fewer the groups, the more fused the language: each suffix carries more
meaning, and a learner can no longer build a cell they never saw out of
pieces they did see. That difference is what the study measures.
"""

from __future__ import annotations

from dataclasses import dataclass

from radix.morphology.cells import Cell

Group = tuple[str, ...]
Grouping = tuple[Group, ...]

AGGLUTINATIVE: Grouping = (("person",), ("number",), ("tense",))
INTERMEDIATE: Grouping = (("person",), ("number", "tense"))
FUSIONAL: Grouping = (("person", "number", "tense"),)


@dataclass(frozen=True)
class Language:
    name: str
    groups: Grouping
    # One table per group, from that group's values to its suffix, e.g.
    # {("pl",): "ka", ("sg",): ""}. An empty suffix is not written.
    suffixes: tuple[dict[tuple[str, ...], str], ...]

    def inflect(self, stem: str, cell: Cell) -> str:
        pieces = [stem]
        for group, table in zip(self.groups, self.suffixes):
            suffix = table[tuple(getattr(cell, feature) for feature in group)]
            if suffix:
                pieces.append(suffix)
        return "-".join(pieces)
