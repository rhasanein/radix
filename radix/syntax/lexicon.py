"""The words the parser knows, loaded from data/lexicon.json.

A noun carries what the mechanisms ask about: gender for agreement, a
category for semantics, and whether it takes tanween for case. A verb
carries the categories it accepts as subject and as object.
"""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path

from radix.arabic import ALEF, TA, normalize
from radix.syntax.models import Gender, Noun, Verb

LEXICON_PATH = Path(__file__).parent.parent / "data" / "lexicon.json"


class Lexicon:
    def __init__(self, nouns: list[Noun], verbs: list[Verb]):
        self._nouns = {normalize(n.word): n for n in nouns}
        self._verbs = {normalize(v.word): v for v in verbs}

    @classmethod
    def from_dict(cls, data: dict) -> Lexicon:
        nouns = [
            Noun(
                word=n["word"],
                gloss=n["gloss"],
                gender=Gender(n["gender"]),
                category=n["category"],
                tanween=n.get("tanween", False),
            )
            for n in data["nouns"]
        ]
        verbs = [
            Verb(
                word=v["word"],
                gloss=v["gloss"],
                subjects=frozenset(v["subjects"]),
                objects=frozenset(v["objects"]),
            )
            for v in data["verbs"]
        ]
        return cls(nouns, verbs)

    @classmethod
    def load(cls, path: Path = LEXICON_PATH) -> Lexicon:
        with open(path, encoding="utf-8") as f:
            return cls.from_dict(json.load(f))

    @property
    def nouns(self) -> list[Noun]:
        return list(self._nouns.values())

    @property
    def verbs(self) -> list[Verb]:
        return list(self._verbs.values())

    def noun(self, bare: str) -> tuple[Noun, bool] | None:
        """Find a noun by its lookup spelling.

        The flag says whether the spelling ended in a tanween alif, which is
        the one case ending still visible when no vowels are written:
        خالدا is خالد in the accusative.
        """
        if bare in self._nouns:
            return self._nouns[bare], False
        stem = bare.removesuffix(ALEF)
        if stem != bare and stem in self._nouns and self._nouns[stem].tanween:
            return self._nouns[stem], True
        return None

    def verb(self, bare: str) -> tuple[Verb, Gender] | None:
        """Find a verb, reading a final ت as the feminine suffix: ضربت."""
        if bare in self._verbs:
            return self._verbs[bare], Gender.MASCULINE
        stem = bare.removesuffix(TA)
        if stem != bare and stem in self._verbs:
            return self._verbs[stem], Gender.FEMININE
        return None


@cache
def default_lexicon() -> Lexicon:
    return Lexicon.load()
