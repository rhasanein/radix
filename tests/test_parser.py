"""The parser's contract: who the subject is, and which mechanism said so.

Each row of CONTRACT is a judgement a reader of Arabic would make. A change
that breaks a row changes what the parser believes about Arabic, so it needs
a linguistic reason, not just a code reason.
"""

from __future__ import annotations

import pytest

from radix.syntax import RANKING, ParseError, parse
from radix.syntax.lexicon import Lexicon
from radix.syntax.models import Case, Stance, Status
from radix.syntax.tokens import read_word

R, P, A, U = Status.RESOLVED, Status.PREFERRED, Status.AMBIGUOUS, Status.UNGRAMMATICAL

CONTRACT = [
    # sentence, status, subject's gloss, deciding mechanism
    # Agreement: the feminine ت rules out a masculine subject.
    ("ضربت موسى سلمى", R, "salma", "agreement"),
    ("ضربت سلمى موسى", R, "salma", "agreement"),
    # A woman named right after a masculine verb would need the ت, so she
    # must be the object: this is VOS, and agreement overrides word order.
    ("ضرب سلمى موسى", R, "musa", "agreement"),
    # A feminine subject separated from a masculine verb is allowed, only
    # less usual, so Musa is preferred, not forced.
    ("ضرب موسى سلمى", P, "musa", "agreement"),
    # Both feminine: agreement cannot tell, so word order does.
    ("ضربت سلمى ليلى", P, "salma", "word_order"),
    # Case marking decides even against word order (VOS).
    ("ضَرَبَ خَالِدًا زَيْدٌ", R, "zaid", "case"),
    # With no vowels written, the tanween alif still marks the accusative.
    ("ضرب خالدا زيد", R, "zaid", "case"),
    # Diptotes show case with a single vowel.
    ("ساعدت مريمَ فاطمةُ", R, "fatima", "case"),
    # Nothing but order tells two men apart: the subject must come first.
    ("ضرب موسى عيسى", P, "musa", "word_order"),
    ("ضرب عيسى موسى", P, "isa", "word_order"),
    # People eat bread, bread does not eat people.
    ("أكل الخبز موسى", P, "musa", "semantics"),
    ("أكل موسى الخبز", P, "musa", "semantics"),
    # Semantics outranks the soft half of agreement.
    ("أكل الخبز سلمى", P, "salma", "semantics"),
    ("قرأ الكتاب سلمى", P, "salma", "semantics"),
    # Grammar beats plausibility: with the case marked, the bread eats Musa.
    ("أَكَلَ الخبزُ موسى", R, "bread", "case"),
    # And with the ت, the apple eats Musa.
    ("أكلت التفاحة موسى", R, "apple", "agreement"),
    # Verb second: the noun before the verb is the subject (SVO).
    ("موسى ضرب عيسى", P, "musa", "word_order"),
    ("سلمى ضربت موسى", R, "salma", "agreement"),
    # A fronted accusative is the object (OVS).
    ("خالدًا ضرب زيدٌ", R, "zaid", "case"),
    # No reading survives: a feminine verb with two men.
    ("ضربت موسى عيسى", U, None, None),
    # Both nouns nominative: neither can be the object.
    ("ضرب خالدٌ زيدٌ", U, None, None),
]


@pytest.mark.parametrize(("sentence", "status", "subject", "decided_by"), CONTRACT)
def test_contract(sentence, status, subject, decided_by):
    result = parse(sentence)
    assert result.status is status
    assert result.decided_by == decided_by
    if subject is None:
        assert result.best is None
    else:
        assert result.best.subject.noun.gloss == subject


def test_preferred_reading_reports_its_evidence_and_conflicts():
    """The shape the plan asks for: evidence for the winner, and what opposed it."""
    best = parse("أكل الخبز موسى").best
    assert best.subject.text == "موسى"
    assert best.evidence == ["semantics", "agreement"]
    assert best.conflicts == ["word_order"]


def test_grammar_keeps_an_implausible_reading_and_says_so():
    best = parse("أَكَلَ الخبزُ موسى").best
    assert best.grammatical
    assert "semantics" in best.conflicts


# Mechanism toggles and ranking


def test_turning_off_the_deciding_mechanism_hands_the_choice_down():
    result = parse("ضربت موسى سلمى", ["case", "semantics", "word_order"])
    assert result.status is P
    assert result.decided_by == "word_order"
    assert result.best.subject.noun.gloss == "musa"


def test_with_no_mechanisms_everything_is_ambiguous():
    result = parse("ضربت موسى سلمى", [])
    assert result.status is A
    assert result.best is None
    assert all(r.verdicts == () for r in result.readings)


def test_without_word_order_two_men_are_ambiguous():
    result = parse("ضرب موسى عيسى", ["case", "agreement", "semantics"])
    assert result.status is A


def test_ranking_order_is_the_order_given():
    """Put word order above semantics and the bread eats Musa."""
    result = parse("أكل الخبز موسى", ["word_order", "semantics"])
    assert result.decided_by == "word_order"
    assert result.best.subject.noun.gloss == "bread"


def test_only_enabled_mechanisms_give_verdicts():
    result = parse("ضربت موسى سلمى", ["agreement"])
    assert [v.mechanism for v in result.readings[0].verdicts] == ["agreement"]


@pytest.mark.parametrize(
    ("mechanisms", "message"),
    [(["syntax"], "unknown mechanism"), (["case", "case"], "twice")],
)
def test_bad_mechanism_lists_are_refused(mechanisms, message):
    with pytest.raises(ValueError, match=message):
        parse("ضرب موسى عيسى", mechanisms)


# Agreement's exceptions, one at a time


def _agreement(sentence: str, subject: str):
    reading = next(
        r for r in parse(sentence).readings if r.subject.noun.gloss == subject
    )
    return reading.verdict("agreement")


def test_a_subject_before_the_verb_must_agree():
    assert _agreement("سلمى ضرب موسى", "salma").fatal


def test_a_feminine_non_person_right_after_the_verb_may_skip_the_ta():
    verdict = _agreement("حمل القطة موسى", "cat")
    assert verdict.stance is Stance.OPPOSES
    assert not verdict.fatal


# Reading words


@pytest.mark.parametrize(
    ("word", "bare", "ending"),
    [
        ("زيدٌ", "زيد", Case.NOMINATIVE),
        ("الخبزُ", "الخبز", Case.NOMINATIVE),
        ("مريمَ", "مريم", Case.ACCUSATIVE),
        ("خالدًا", "خالد", Case.ACCUSATIVE),
        ("خالداً", "خالد", Case.ACCUSATIVE),  # the tanween written on the alif
        ("الخبزِ", "الخبز", Case.GENITIVE),
        ("ضَرَبَتْ", "ضربت", None),  # sukun is not a case vowel
        ("موسى", "موسى", None),
        ("أكل", "اكل", None),  # hamza seats fold to a plain alef
        ("سلـــمى", "سلمى", None),  # tatweel is decoration
    ],
)
def test_read_word(word, bare, ending):
    token = read_word(word)
    assert (token.bare, token.ending) == (bare, ending)


def test_unvowelled_alif_is_an_ending_only_for_nouns_with_tanween():
    lexicon = Lexicon.load()
    noun, alif = lexicon.noun("خالدا")
    assert noun.gloss == "khalid" and alif
    assert lexicon.noun("مريما") is None  # a diptote never takes tanween


def test_hamza_spelling_does_not_matter():
    assert parse("اكل الخبز موسى") == parse("اكل الخبز موسى")
    assert parse("اكل الخبز موسى").best.subject.noun.gloss == "musa"


def test_punctuation_is_ignored():
    assert parse("أكل الخبزَ موسى.").best.subject.noun.gloss == "musa"


# Sentences outside what the parser reads


@pytest.mark.parametrize(
    ("sentence", "message"),
    [
        ("ضربت موسى", "got 2 words"),
        ("ضربت موسى سلمى اليوم", "got 4 words"),
        ("طبخ موسى سلمى", "unknown word: طبخ"),
        ("موسى سلمى عيسى", "found 0"),
        ("ضرب أكل موسى", "found 2"),
        ("موسى سلمى ضربت", "first or second"),
    ],
)
def test_out_of_scope_sentences_raise_parse_error(sentence, message):
    with pytest.raises(ParseError, match=message):
        parse(sentence)


def test_to_dict_is_json_ready():
    result = parse("أكل الخبز موسى").to_dict()
    assert result["status"] == "preferred"
    assert result["decided_by"] == "semantics"
    assert result["mechanisms"] == list(RANKING)
    best = result["readings"][result["best"]]
    assert best["subject"] == {"word": "موسى", "gloss": "musa"}
    assert best["conflicts"] == ["word_order"]
    assert best["verdicts"][0] == {
        "mechanism": "case",
        "stance": "silent",
        "fatal": False,
        "reason": "no case ending is visible",
    }
