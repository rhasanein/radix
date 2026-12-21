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

from radix.morphology.cells import Cell, all_cells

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

    def paradigm(self, stem: str) -> dict[Cell, str]:
        return {cell: self.inflect(stem, cell) for cell in all_cells()}

    @property
    def inventory(self) -> int:
        """How many suffixes a learner has to memorize.

        This grows as a sum of the group sizes for an agglutinative language
        (3 + 1 + 1 = 5) and as their product for a fusional one (3 * 2 * 2 = 12).
        """
        return sum(1 for table in self.suffixes for suffix in table.values() if suffix)

    def buildable_from_rest(self, cell: Cell) -> bool:
        """Whether a learner who saw every other cell has seen each suffix here.

        This is the held-out-cell test as a yes or no. Rathi, Hahn and Futrell
        (2021) grade the same idea as the surprisal of the held-out form.
        """
        rest = {
            suffix
            for other in all_cells()
            if other != cell
            for suffix in self._suffixes(other)
        }
        return all(suffix in rest for suffix in self._suffixes(cell))

    def _suffixes(self, cell: Cell) -> list[str]:
        return self.inflect("", cell).split("-")[1:]
