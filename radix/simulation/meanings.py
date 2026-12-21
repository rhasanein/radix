"""What a chain's language has words for: a verb in one of the 12 cells."""

from __future__ import annotations

from random import Random
from typing import NamedTuple

from radix.morphology.cells import Cell, all_cells
from radix.morphology.generator import make_stems
from radix.morphology.languages import Language

VERBS = ("walk", "eat", "see", "sleep")

_PERSON = {"1": "first person", "2": "second person", "3": "third person"}
_NUMBER = {"sg": "singular", "pl": "plural"}


class Meaning(NamedTuple):
    verb: str
    cell: Cell

    def describe(self) -> str:
        """How a learner reads the meaning: "walk, first person plural, past"."""
        person, number, tense = self.cell
        return f"{self.verb}, {_PERSON[person]} {_NUMBER[number]}, {tense}"


def all_meanings(verbs: tuple[str, ...] = VERBS) -> list[Meaning]:
    return [Meaning(verb, cell) for verb in verbs for cell in all_cells()]


def speak(
    language: Language, seed: int, verbs: tuple[str, ...] = VERBS
) -> dict[Meaning, str]:
    """Generation zero: every meaning in `language`, with stems drawn from `seed`."""
    stems = dict(zip(verbs, make_stems(Random(seed), len(verbs))))
    return {m: language.inflect(stems[m.verb], m.cell) for m in all_meanings(verbs)}
