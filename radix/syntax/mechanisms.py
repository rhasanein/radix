"""The four kinds of evidence the parser weighs.

Each mechanism looks at one reading (a subject and an object for the
sentence's verb) and returns a Verdict. Case and agreement are grammar: a
fatal verdict means the reading is not Arabic. Semantics and word order are
preferences: they can oppose a reading but never rule it out, so أكل الخبزُ
موسى ("the bread ate Musa", with the case marked) stays grammatical, just odd.
"""

from __future__ import annotations

from collections.abc import Callable

from radix.syntax.models import (
    Case,
    Gender,
    NounUse,
    Sentence,
    Stance,
    VerbUse,
    Verdict,
)

Mechanism = Callable[[Sentence, NounUse, NounUse], Verdict]

_CASE_FOR = {"subject": Case.NOMINATIVE, "object": Case.ACCUSATIVE}


def case(sentence: Sentence, subject: NounUse, object: NounUse) -> Verdict:
    """The subject is nominative and the object accusative, where it shows."""
    return case_of((subject, "subject"), (object, "object"))


def case_of(*roles: tuple[NounUse, str]) -> Verdict:
    """The case rule for however many nouns a verb has: قال has only a subject."""
    for noun, role in roles:
        if noun.case is not None and noun.case is not _CASE_FOR[role]:
            reason = f"{noun.text} is {noun.case.value}, so it cannot be the {role}"
            return Verdict("case", Stance.OPPOSES, reason, fatal=True)

    shown = [f"{n.text} is {n.case.value}" for n, _ in roles if n.case is not None]
    if not shown:
        return Verdict("case", Stance.SILENT, "no case ending is visible")
    return Verdict("case", Stance.SUPPORTS, " and ".join(shown))


def agreement(sentence: Sentence, subject: NounUse, object: NounUse) -> Verdict:
    """The verb's gender matches its subject, whatever the object is."""
    return agreement_of(sentence.verb, subject)


def agreement_of(verb: VerbUse, subject: NounUse) -> Verdict:
    """Gender agreement, with the exceptions Arabic allows.

    A subject before the verb needs full agreement. After the verb, a
    feminine ت rules out a masculine subject, and a woman named right after
    the verb needs the ت. A feminine subject separated from the verb, or one
    that is not a person, may go without it, so that only counts against.
    """
    noun = subject.noun
    if verb.gender is noun.gender:
        reason = f"{verb.text} and {subject.text} are both {noun.gender.value}"
        return Verdict("agreement", Stance.SUPPORTS, reason)

    mismatch = (
        f"{verb.text} is {verb.gender.value} but {subject.text} is {noun.gender.value}"
    )
    if subject.position < verb.position:
        reason = f"{mismatch}, and a subject before its verb must agree"
        return Verdict("agreement", Stance.OPPOSES, reason, fatal=True)
    if verb.gender is Gender.FEMININE:
        reason = f"{mismatch}, and a feminine verb cannot take a masculine subject"
        return Verdict("agreement", Stance.OPPOSES, reason, fatal=True)
    if noun.human and subject.position == verb.position + 1:
        reason = f"{mismatch}, and a woman named right after the verb needs its ت"
        return Verdict("agreement", Stance.OPPOSES, reason, fatal=True)
    reason = f"{mismatch}: allowed here, though the feminine ت is more usual"
    return Verdict("agreement", Stance.OPPOSES, reason)


_KIND = {
    "person": "a person",
    "animal": "an animal",
    "food": "food",
    "drink": "a drink",
    "text": "a text",
}


def semantics(sentence: Sentence, subject: NounUse, object: NounUse) -> Verdict:
    """The subject is something that can do the verb, and the object something
    it can be done to."""
    verb = sentence.verb.verb
    problems = []
    if subject.noun.category not in verb.subjects:
        problems.append(
            f"{subject.text} is {_KIND[subject.noun.category]}, which cannot {verb.gloss}"
        )
    if object.noun.category not in verb.objects:
        problems.append(
            f"{object.text} is {_KIND[object.noun.category]}, which one cannot {verb.gloss}"
        )
    if problems:
        return Verdict("semantics", Stance.OPPOSES, "; ".join(problems))
    reason = (
        f"{_KIND[subject.noun.category]} can {verb.gloss} {_KIND[object.noun.category]}"
    )
    return Verdict("semantics", Stance.SUPPORTS, reason)


def word_order(sentence: Sentence, subject: NounUse, object: NounUse) -> Verdict:
    """The subject comes before the object, the order Arabic falls back on."""
    if subject.position < object.position:
        return Verdict(
            "word_order", Stance.SUPPORTS, "the subject comes first, the usual order"
        )
    return Verdict(
        "word_order",
        Stance.OPPOSES,
        "the object comes first, which is allowed but marked",
    )


MECHANISMS: dict[str, Mechanism] = {
    "case": case,
    "agreement": agreement,
    "semantics": semantics,
    "word_order": word_order,
}
