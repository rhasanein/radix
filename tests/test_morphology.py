"""The morphology engine: cells, invented languages, and the generator."""

from __future__ import annotations

from random import Random

import pytest

from radix.morphology import FEATURES, Cell, all_cells
from radix.morphology.generator import CONSONANTS, VOWELS, make_syllables


def test_cells_follow_the_features():
    assert Cell._fields == tuple(FEATURES)


def test_there_are_twelve_cells():
    cells = all_cells()
    assert len(cells) == 12
    assert len(set(cells)) == 12
    assert Cell("1", "pl", "past") in cells


def test_syllables_are_reproducible():
    assert make_syllables(Random(7), 10) == make_syllables(Random(7), 10)
    assert make_syllables(Random(7), 10) != make_syllables(Random(8), 10)


def test_syllables_are_distinct_consonant_vowel_pairs():
    syllables = make_syllables(Random(0), 40)
    assert len(set(syllables)) == 40
    assert all(s[0] in CONSONANTS and s[1] in VOWELS for s in syllables)


def test_cannot_ask_for_more_syllables_than_exist():
    with pytest.raises(ValueError):
        make_syllables(Random(0), len(CONSONANTS) * len(VOWELS) + 1)
