"""Iterated learning: meanings, chains, learners and what they measure."""

from __future__ import annotations

from itertools import pairwise
from random import Random

import pytest

from radix.morphology import Cell
from radix.morphology.generator import generate_pair, make_stems
from radix.simulation.chain import run_chain
from radix.simulation.learners import ExemplarLearner
from radix.simulation.meanings import VERBS, Meaning, all_meanings, speak
from radix.simulation.metrics import (
    _distance,
    compositionality,
    distinct_words,
    endings,
    summarize,
)


def test_stems_are_distinct_and_three_letters():
    stems = make_stems(Random(1), 20)
    assert len(set(stems)) == 20
    assert all(len(stem) == 3 for stem in stems)


def test_a_meaning_reads_as_words():
    meaning = Meaning("walk", Cell("1", "pl", "past"))
    assert meaning.describe() == "walk, first person plural, past"


def test_generation_zero_has_a_word_for_every_meaning():
    a, _ = generate_pair(2)
    words = speak(a, seed=2)
    assert list(words) == all_meanings()
    assert len(words) == len(VERBS) * 12
    assert len(set(words.values())) == len(words)


def chain_of(language, learner, bottleneck=24, generations=3, seed=0):
    return run_chain(speak(language, seed), learner, generations, bottleneck, seed)


def test_a_chain_has_one_generation_per_learner_plus_the_start():
    a, _ = generate_pair(0)
    chain = chain_of(a, ExemplarLearner(), generations=5)
    assert [g.number for g in chain] == [0, 1, 2, 3, 4, 5]
    assert all(len(g.seen) == 24 for g in chain[1:])
    assert all(len(g.words) == 48 for g in chain)


def test_each_learner_is_taught_by_the_one_before():
    a, _ = generate_pair(0)
    chain = chain_of(a, ExemplarLearner())
    for before, after in pairwise(chain):
        assert all(before.words[m] == word for m, word in after.seen.items())


def test_the_same_seed_gives_the_same_chain():
    a, _ = generate_pair(0)
    assert chain_of(a, ExemplarLearner()) == chain_of(a, ExemplarLearner())


def test_without_a_bottleneck_nothing_changes():
    _, b = generate_pair(0)
    chain = chain_of(b, ExemplarLearner(), bottleneck=48)
    assert chain[-1].words == chain[0].words


def test_the_bottleneck_must_fit_the_language():
    a, _ = generate_pair(0)
    with pytest.raises(ValueError):
        chain_of(a, ExemplarLearner(), bottleneck=49)


def test_the_exemplar_learner_borrows_the_nearest_ending():
    walk = Meaning("walk", Cell("1", "sg", "present"))
    eat = Meaning("eat", Cell("2", "pl", "present"))
    seen = {walk: "dak-mi", eat: "pel-so-ka"}
    asked = [Meaning("walk", Cell("2", "pl", "past"))]
    # walk/1/sg/present shares the verb only; eat/2/pl/present shares person
    # and number, so its whole ending goes onto walk's stem
    assert ExemplarLearner().learn(seen, asked) == {asked[0]: "dak-so-ka"}


def test_an_agglutinative_start_is_fully_compositional():
    a, b = generate_pair(4)
    assert compositionality(speak(a, 4)) == 1.0
    assert compositionality(speak(b, 4)) == 0.0


def test_endings_counts_what_follows_the_stem():
    a, b = generate_pair(4)
    assert endings(speak(a, 4)) == 12
    assert endings(speak(b, 4)) == 12


def test_merged_words_lower_distinct_words():
    walk = Meaning("walk", Cell("1", "sg", "present"))
    eat = Meaning("eat", Cell("1", "sg", "present"))
    assert distinct_words({walk: "dak-mi", eat: "pel-mi"}) == 1.0
    assert distinct_words({walk: "dak-mi", eat: "dak-mi"}) == 0.5


@pytest.mark.parametrize(
    ("a", "b", "distance"),
    [
        ("dak", "dak", 0),
        ("dak-mi", "dak-mu", 1),
        ("dak", "", 3),
        ("kitten", "sitting", 3),
    ],
)
def test_edit_distance(a, b, distance):
    assert _distance(a, b) == distance


def test_a_summary_row_per_generation():
    _, b = generate_pair(0)
    rows = summarize(chain_of(b, ExemplarLearner(), generations=4))
    assert [row["generation"] for row in rows] == [0, 1, 2, 3, 4]
    assert "transmission_error" not in rows[0]
    assert all(0 <= row["unseen_accuracy"] <= 1 for row in rows[1:])


def test_a_collapsed_language_is_not_compositional():
    # One word for everything: its pieces turn up everywhere, but it says
    # nothing, so it scores zero.
    words = {m: "dak-mi" for m in all_meanings(("walk",))}
    assert compositionality(words) == 0.0


def test_the_baseline_wears_an_agglutinative_language_down():
    a, _ = generate_pair(0)
    rows = summarize(chain_of(a, ExemplarLearner(), generations=8))
    assert rows[0]["compositionality"] == 1.0
    assert rows[-1]["compositionality"] < 0.5
    assert rows[-1]["distinct_words"] < rows[0]["distinct_words"]
