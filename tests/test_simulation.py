"""Iterated learning: meanings, chains, learners and what they measure."""

from __future__ import annotations

from random import Random

from radix.morphology import Cell
from radix.morphology.generator import generate_pair, make_stems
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
