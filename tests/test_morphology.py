"""The morphology engine: cells, invented languages, and the generator."""

from __future__ import annotations

from random import Random

import pytest

from radix.morphology import FEATURES, Cell, all_cells
from radix.morphology.generator import CONSONANTS, VOWELS, make_syllables
from radix.morphology.languages import AGGLUTINATIVE, FUSIONAL, Language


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


# The two languages from the study's first table, written by hand.
DAK_A = Language(
    "A",
    AGGLUTINATIVE,
    (
        {("1",): "mi", ("2",): "so", ("3",): "ne"},
        {("sg",): "", ("pl",): "ka"},
        {("present",): "", ("past",): "tu"},
    ),
)
DAK_B = Language(
    "B",
    FUSIONAL,
    (
        {
            ("1", "sg", "present"): "zo",
            ("1", "pl", "present"): "ru",
            ("1", "sg", "past"): "fe",
            ("1", "pl", "past"): "li",
            ("2", "sg", "present"): "pa",
            ("2", "pl", "present"): "ve",
            ("2", "sg", "past"): "ja",
            ("2", "pl", "past"): "gi",
            ("3", "sg", "present"): "wu",
            ("3", "pl", "present"): "go",
            ("3", "sg", "past"): "ho",
            ("3", "pl", "past"): "bi",
        },
    ),
)

FIRST_TABLE = [
    # meaning, language A, language B
    (Cell("1", "sg", "present"), "dak-mi", "dak-zo"),  # I walk
    (Cell("1", "pl", "present"), "dak-mi-ka", "dak-ru"),  # we walk
    (Cell("1", "sg", "past"), "dak-mi-tu", "dak-fe"),  # I walked
    (Cell("1", "pl", "past"), "dak-mi-ka-tu", "dak-li"),  # we walked
]


@pytest.mark.parametrize(("cell", "a", "b"), FIRST_TABLE)
def test_first_table(cell, a, b):
    assert DAK_A.inflect("dak", cell) == a
    assert DAK_B.inflect("dak", cell) == b
