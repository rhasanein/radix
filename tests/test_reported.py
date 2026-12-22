"""Reported speech: قال, a speaker, and a sentence inside the sentence."""

from __future__ import annotations

import pytest

from radix.compiler import compile_sentence, to_lisp
from radix.compiler.to_javascript import MAX_DEPTH


@pytest.mark.parametrize(
    ("sentence", "lisp"),
    [
        (
            "قال موسى ضربت سلمى عيسى",
            "(say :agent musa :message (hit :agent salma :patient isa))",
        ),
        # The feminine قالت with a feminine speaker.
        (
            "قالت ليلى أكل الخبز زيد",
            "(say :agent layla :message (eat :agent zaid :patient bread))",
        ),
        # A colon after the speaker is punctuation, not a word.
        (
            "قال موسى: ضرب عيسى سلمى",
            "(say :agent musa :message (hit :agent isa :patient salma))",
        ),
        # Reports nest: Musa said that Salma said that Zaid helped Khalid.
        (
            "قال موسى قالت سلمى ساعد خالدا زيد",
            (
                "(say :agent musa :message"
                " (say :agent salma :message (help :agent zaid :patient khalid)))"
            ),
        ),
    ],
)
def test_reported_sentences(sentence, lisp):
    assert to_lisp(sentence) == lisp


def test_reported_sentence_compiles_to_nested_calls():
    assert compile_sentence("قال موسى ضربت سلمى عيسى") == (
        "say({agent: musa, message: hit({agent: salma, patient: isa})});"
    )


@pytest.mark.parametrize(
    ("sentence", "error"),
    [
        ("قالت موسى ضرب عيسى سلمى", "needs a feminine speaker"),
        ("قال موسى", "needs a speaker and a sentence"),
        ("قال عمر ضرب عيسى سلمى", "unknown word: عمر"),
        # The message has to compile on its own terms.
        ("قال موسى ضربت موسى عيسى", "ungrammatical"),
    ],
)
def test_bad_reports_do_not_compile(sentence, error):
    with pytest.raises(ValueError, match=error):
        to_lisp(sentence)


def test_reports_nest_as_deep_as_stage_2_reads():
    said = "قال موسى "
    deepest = said * (MAX_DEPTH - 1) + "ضرب عيسى سلمى"
    assert compile_sentence(deepest).count("say(") == MAX_DEPTH - 1
    with pytest.raises(ValueError, match="nest more than 99 deep"):
        to_lisp(said + deepest)
