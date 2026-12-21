"""Learners for a chain."""

from __future__ import annotations

from radix.simulation.chain import Words
from radix.simulation.meanings import Meaning


class ExemplarLearner:
    """A baseline that never takes an ending apart.

    It keeps the stem of each verb it has seen and the whole ending of each
    word. A meaning it saw is said as it heard it. A meaning it didn't see
    borrows the ending of the most similar meaning it did see, on the right
    stem. A learner like this can't build "we walked" from "we walk" and
    "I walked", which is what the Claude learner is measured against.
    """

    def learn(self, seen: Words, asked: list[Meaning]) -> Words:
        stems = {m.verb: word.split("-")[0] for m, word in seen.items()}
        words = {}
        for meaning in asked:
            if meaning in seen:
                words[meaning] = seen[meaning]
                continue
            nearest = max(seen, key=lambda other: _shared(meaning, other))
            stem, _, ending = seen[nearest].partition("-")
            stem = stems.get(meaning.verb, stem)
            words[meaning] = f"{stem}-{ending}" if ending else stem
        return words


def _shared(a: Meaning, b: Meaning) -> int:
    """How many of verb, person, number and tense two meanings agree on."""
    return (a.verb == b.verb) + sum(x == y for x, y in zip(a.cell, b.cell))
