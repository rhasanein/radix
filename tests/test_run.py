"""Running the output: the program should act out who did what."""

from __future__ import annotations

import shutil

import pytest

from radix.compiler.run import PAST, prelude, run_javascript, run_sentence
from radix.syntax.lexicon import default_lexicon

needs_node = pytest.mark.skipif(
    shutil.which("node") is None, reason="node is not installed"
)


def test_prelude_defines_every_word():
    js = prelude()
    lexicon = default_lexicon()
    for noun in lexicon.nouns:
        assert f'const {noun.gloss} = "{noun.gloss}";' in js
    for verb in lexicon.verbs:
        assert f"function {verb.gloss}({{agent, patient}})" in js


def test_every_verb_has_a_past_tense():
    assert {v.gloss for v in default_lexicon().verbs} <= PAST.keys()


@needs_node
@pytest.mark.parametrize(
    ("sentence", "said"),
    [
        # The ت makes the feminine noun the agent, though it is named last.
        ("ضربت موسى سلمى", "salma hit musa"),
        # Without it, the first noun is.
        ("ضرب موسى سلمى", "musa hit salma"),
        # Semantics: bread does not eat, so Musa does.
        ("أكل الخبز موسى", "musa ate bread"),
        # Case: the tanween alif marks خالدا as the object.
        ("ساعد خالدا زيد", "zaid helped khalid"),
        # Reported speech: the inner call runs first and becomes the message.
        ("قال موسى ضربت سلمى عيسى", "musa said: salma hit isa"),
        ("قال موسى قالت سلمى أكل الخبز زيد", "musa said: salma said: zaid ate bread"),
    ],
)
def test_sentence_runs(sentence, said):
    assert run_sentence(sentence) == said


@needs_node
def test_a_failing_program_is_an_error():
    # sing is not in the lexicon, so the prelude does not define it.
    with pytest.raises(ValueError, match="sing is not defined"):
        run_javascript("sing({agent: musa, patient: salma});")


def test_running_without_node_is_an_error(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _: None)
    with pytest.raises(ValueError, match="node is not installed"):
        run_javascript("hit({agent: musa, patient: salma});")
