"""The morphology engine: cells, invented languages, and the generator."""

from __future__ import annotations

from random import Random

import pytest

from radix.morphology import FEATURES, Cell, all_cells
from radix.morphology.generator import (
    CONSONANTS,
    VOWELS,
    generate_languages,
    generate_pair,
    make_syllables,
)
from radix.morphology.languages import AGGLUTINATIVE, FUSIONAL, INTERMEDIATE, Language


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


def suffixes_of(language):
    return {s for table in language.suffixes for s in table.values() if s}


def test_same_seed_same_languages():
    assert generate_pair(3) == generate_pair(3)
    assert generate_pair(3) != generate_pair(4)


def test_languages_share_no_syllable():
    a, b = generate_pair(3)
    assert not suffixes_of(a) & suffixes_of(b)


def test_generated_forms_have_the_shape_of_their_language():
    a, b = generate_pair(5)
    we_walked = Cell("1", "pl", "past")
    i_walk = Cell("1", "sg", "present")
    assert len(a.inflect("dak", we_walked).split("-")) == 4
    assert len(a.inflect("dak", i_walk).split("-")) == 2
    assert len(b.inflect("dak", we_walked).split("-")) == 2
    assert len(b.inflect("dak", i_walk).split("-")) == 2


def test_the_middle_language_fuses_number_and_tense():
    middle = generate_languages(5, {"M": INTERMEDIATE})["M"]
    assert len(middle.inflect("dak", Cell("1", "pl", "past")).split("-")) == 3
    assert len(middle.inflect("dak", Cell("1", "sg", "present")).split("-")) == 2


@pytest.mark.parametrize("language", [DAK_A, DAK_B])
def test_a_new_verb_gets_twelve_different_forms(language):
    forms = language.paradigm("pel")
    assert list(forms) == all_cells()
    assert len(set(forms.values())) == 12
    assert all(form.startswith("pel") for form in forms.values())


def test_inventory_grows_as_a_sum_or_a_product():
    languages = generate_languages(
        9, {"A": AGGLUTINATIVE, "M": INTERMEDIATE, "B": FUSIONAL}
    )
    assert languages["A"].inventory == 5
    assert languages["M"].inventory == 6
    assert languages["B"].inventory == 12


def test_every_agglutinative_cell_can_be_built_from_the_rest():
    assert all(DAK_A.buildable_from_rest(cell) for cell in all_cells())


def test_no_fusional_cell_can_be_built_from_the_rest():
    assert not any(DAK_B.buildable_from_rest(cell) for cell in all_cells())


def test_the_middle_language_survives_one_held_out_cell():
    # Holding out "we walked" still leaves "you (pl) walked", which carries
    # the same pl-past suffix. Separating M from A needs a bigger hold-out,
    # such as every pl-past cell at once.
    middle = generate_languages(9, {"M": INTERMEDIATE})["M"]
    assert all(middle.buildable_from_rest(cell) for cell in all_cells())
