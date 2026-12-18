"""The parser's vocabulary: lexicon entries, words in a sentence, and verdicts.

Everything is a frozen dataclass, so a parse is a value: two parses of the
same sentence with the same mechanisms compare equal.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Gender(str, Enum):
    MASCULINE = "masculine"
    FEMININE = "feminine"


class Case(str, Enum):
    NOMINATIVE = "nominative"
    ACCUSATIVE = "accusative"
    GENITIVE = "genitive"


class Stance(str, Enum):
    """What one mechanism says about one reading."""

    SUPPORTS = "supports"
    OPPOSES = "opposes"
    SILENT = "silent"


class Status(str, Enum):
    """How a sentence came out.

    RESOLVED: grammar leaves one reading; the rest break a constraint.
    PREFERRED: grammar leaves several readings and softer evidence picks one.
    AMBIGUOUS: grammar leaves several readings and nothing tells them apart.
    UNGRAMMATICAL: every reading breaks a constraint.
    """

    RESOLVED = "resolved"
    PREFERRED = "preferred"
    AMBIGUOUS = "ambiguous"
    UNGRAMMATICAL = "ungrammatical"


@dataclass(frozen=True)
class Noun:
    word: str
    gloss: str  # an ASCII name the compiler can use: "musa", "bread"
    gender: Gender
    category: str  # "person", "animal", "food", "drink" or "text"
    # Fully declined nouns (خالد, زيد) take tanween, so their accusative is
    # spelled with an extra alif even when no vowels are written: خالدا.
    tanween: bool = False

    @property
    def human(self) -> bool:
        return self.category == "person"


@dataclass(frozen=True)
class Verb:
    word: str  # the masculine past form: ضرب
    gloss: str  # "hit"
    subjects: frozenset[str]  # categories that can do it
    objects: frozenset[str]  # categories it can be done to


@dataclass(frozen=True)
class Token:
    text: str  # as written, vowels included
    bare: str  # the lookup spelling, with a tanween alif removed
    ending: Case | None  # the case its last vowel shows, if any


@dataclass(frozen=True)
class NounUse:
    """A noun as it appears in one sentence."""

    noun: Noun
    text: str
    case: Case | None  # the case this spelling makes visible
    position: int


@dataclass(frozen=True)
class VerbUse:
    verb: Verb
    text: str
    gender: Gender  # feminine if it carries the suffix ت
    position: int


@dataclass(frozen=True)
class Sentence:
    text: str
    verb: VerbUse
    nouns: tuple[NounUse, NounUse]  # in the order they were written


@dataclass(frozen=True)
class Verdict:
    mechanism: str
    stance: Stance
    reason: str
    # A fatal verdict is a broken grammatical constraint: the reading is not
    # Arabic. A non-fatal OPPOSES is only a reason to prefer another reading.
    fatal: bool = False


@dataclass(frozen=True)
class Reading:
    """One way to assign the roles, with every enabled mechanism's verdict."""

    subject: NounUse
    object: NounUse
    verdicts: tuple[Verdict, ...]

    @property
    def grammatical(self) -> bool:
        return not any(v.fatal for v in self.verdicts)

    @property
    def evidence(self) -> list[str]:
        return [v.mechanism for v in self.verdicts if v.stance is Stance.SUPPORTS]

    @property
    def conflicts(self) -> list[str]:
        return [v.mechanism for v in self.verdicts if v.stance is Stance.OPPOSES]

    def verdict(self, mechanism: str) -> Verdict:
        return next(v for v in self.verdicts if v.mechanism == mechanism)


@dataclass(frozen=True)
class Parse:
    sentence: Sentence
    mechanisms: tuple[str, ...]  # enabled, in rank order
    readings: tuple[Reading, ...]
    status: Status
    best: Reading | None  # None when ambiguous or ungrammatical
    decided_by: str | None  # the mechanism that told the readings apart

    def to_dict(self) -> dict:
        """A JSON-ready summary, the shape the API returns."""
        s = self.sentence
        return {
            "sentence": s.text,
            "verb": {"word": s.verb.text, "gloss": s.verb.verb.gloss},
            "mechanisms": list(self.mechanisms),
            "status": self.status.value,
            "decided_by": self.decided_by,
            "best": None if self.best is None else self.readings.index(self.best),
            "readings": [_reading_dict(r) for r in self.readings],
        }


def _reading_dict(r: Reading) -> dict:
    return {
        "subject": {"word": r.subject.text, "gloss": r.subject.noun.gloss},
        "object": {"word": r.object.text, "gloss": r.object.noun.gloss},
        "grammatical": r.grammatical,
        "evidence": r.evidence,
        "conflicts": r.conflicts,
        "verdicts": [
            {
                "mechanism": v.mechanism,
                "stance": v.stance.value,
                "fatal": v.fatal,
                "reason": v.reason,
            }
            for v in r.verdicts
        ],
    }
