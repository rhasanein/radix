"""The morphology engine: cells, invented languages, and the generator."""

from __future__ import annotations

from radix.morphology import FEATURES, Cell, all_cells


def test_cells_follow_the_features():
    assert Cell._fields == tuple(FEATURES)


def test_there_are_twelve_cells():
    cells = all_cells()
    assert len(cells) == 12
    assert len(set(cells)) == 12
    assert Cell("1", "pl", "past") in cells
