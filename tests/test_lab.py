"""The lab: the compiler as an answer key, and the agent that uses it."""

from __future__ import annotations

import pytest

from radix.lab import who_did_what


def test_the_verb_ending_says_who_did_it():
    answer = who_did_what("ضربت موسى سلمى")
    assert (answer["doer"], answer["receiver"]) == ("salma", "musa")
    assert answer["decided_by"] == "agreement"
    assert answer["against"] == ["word_order"]


def test_a_case_ending_beats_common_sense():
    answer = who_did_what("أكل الخبزُ موسى")
    assert answer["doer"] == "bread"
    assert answer["decided_by"] == "case"
    assert answer["against"] == ["semantics"]


def test_no_doer_when_both_readings_break_a_rule():
    answer = who_did_what("ضربت موسى عيسى")
    assert answer["status"] == "ungrammatical"
    assert answer["doer"] is None
    assert answer["english"] is None


def test_a_sentence_it_cannot_read_comes_back_as_an_error():
    answer = who_did_what("ضرب موسى سلمى أمس")
    assert answer["error"] == "expected a verb and two nouns, got 4 words"
    assert "doer" not in answer


@pytest.mark.parametrize(
    ("arabic", "english"),
    [
        ("ضربت موسى سلمى", "Salma hit Musa."),
        ("أكل الخبزُ موسى", "The bread ate Musa."),
        ("شربت القطة الماء", "The cat drank the water."),
    ],
)
def test_the_english_twin_is_the_same_event(arabic, english):
    assert who_did_what(arabic)["english"] == english
