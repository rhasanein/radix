"""Who did what to whom, in a three-word Arabic sentence.

    parse("أكل الخبز موسى")  ->  Musa ate the bread, preferred by semantics

The parser reads a verb and two nouns, builds both readings (either noun
can be the subject) and asks each enabled mechanism about each reading.
Then it resolves in two steps:

1. Grammar filters. A reading with a fatal verdict is out. If one reading
   is left, the sentence is RESOLVED; if none, it is UNGRAMMATICAL.
2. Preferences rank. The mechanisms are compared in rank order, as in
   Optimality Theory: the first mechanism that tells the readings apart
   decides, and later ones only break ties. If none does, it is AMBIGUOUS.
"""

from __future__ import annotations

from collections.abc import Sequence

from radix.syntax.lexicon import Lexicon, default_lexicon
from radix.syntax.mechanisms import MECHANISMS
from radix.syntax.models import (
    Case,
    NounUse,
    Parse,
    Reading,
    Sentence,
    Stance,
    Status,
    VerbUse,
)
from radix.syntax.tokens import tokenize

# The default rank. Case rules readings out but never ranks the survivors
# apart. Semantics comes before the soft half of agreement: in أكل الخبز سلمى
# Salma eats the bread, even though a feminine subject without the ت is the
# less usual spelling. Word order comes last: Arabic lets the object come
# first when the meaning makes the roles plain, and requires subject-first
# order only when nothing else tells them apart.
RANKING = ("case", "semantics", "agreement", "word_order")

_SCORE = {Stance.SUPPORTS: 1, Stance.SILENT: 0, Stance.OPPOSES: -1}


class ParseError(ValueError):
    """The sentence is outside what the parser reads: bad shape or unknown word."""


def parse(
    text: str,
    mechanisms: Sequence[str] = RANKING,
    lexicon: Lexicon | None = None,
) -> Parse:
    """Parse `text` using only `mechanisms`, ranked in the order given."""
    mechanisms = tuple(mechanisms)
    unknown = [m for m in mechanisms if m not in MECHANISMS]
    if unknown:
        raise ValueError(f"unknown mechanism: {unknown[0]}")
    if len(set(mechanisms)) != len(mechanisms):
        raise ValueError("a mechanism is listed twice")

    sentence = read_sentence(text, lexicon or default_lexicon())
    first, second = sentence.nouns
    readings = tuple(
        _judge(sentence, subject, object, mechanisms)
        for subject, object in ((first, second), (second, first))
    )
    status, best, decided_by = resolve(readings, mechanisms)
    return Parse(sentence, mechanisms, readings, status, best, decided_by)


def read_sentence(text: str, lexicon: Lexicon) -> Sentence:
    """Find the verb and the two nouns, or raise ParseError saying why not."""
    tokens = tokenize(text)
    if len(tokens) != 3:
        raise ParseError(f"expected a verb and two nouns, got {len(tokens)} words")

    verbs: list[VerbUse] = []
    nouns: list[NounUse] = []
    for position, token in enumerate(tokens):
        if found := lexicon.verb(token.bare):
            verb, gender = found
            verbs.append(VerbUse(verb, token.text, gender, position))
        elif found := lexicon.noun(token.bare):
            noun, alif = found
            case = Case.ACCUSATIVE if alif else token.ending
            nouns.append(NounUse(noun, token.text, case, position))
        else:
            raise ParseError(f"unknown word: {token.text}")

    if len(verbs) != 1:
        raise ParseError(f"expected one verb, found {len(verbs)}")
    if verbs[0].position == 2:
        raise ParseError("the verb must come first or second")
    return Sentence(text.strip(), verbs[0], (nouns[0], nouns[1]))


def resolve(
    readings: Sequence[Reading], ranking: Sequence[str]
) -> tuple[Status, Reading | None, str | None]:
    """Pick the reading the evidence favours: (status, best, decided_by)."""
    survivors = [r for r in readings if r.grammatical]
    if not survivors:
        return Status.UNGRAMMATICAL, None, None
    if len(survivors) == 1:
        ruled_out = [r for r in readings if not r.grammatical]
        decided_by = next(
            (m for m in ranking if any(r.verdict(m).fatal for r in ruled_out)), None
        )
        return Status.RESOLVED, survivors[0], decided_by

    def scores(r: Reading) -> tuple[int, ...]:
        return tuple(_SCORE[r.verdict(m).stance] for m in ranking)

    best, runner_up = sorted(survivors, key=scores, reverse=True)[:2]
    for mechanism, a, b in zip(ranking, scores(best), scores(runner_up)):
        if a != b:
            return Status.PREFERRED, best, mechanism
    return Status.AMBIGUOUS, None, None


def _judge(
    sentence: Sentence, subject: NounUse, object: NounUse, mechanisms: Sequence[str]
) -> Reading:
    verdicts = tuple(MECHANISMS[m](sentence, subject, object) for m in mechanisms)
    return Reading(subject, object, verdicts)
