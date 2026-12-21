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
