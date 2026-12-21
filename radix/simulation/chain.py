"""A transmission chain: each learner is taught by the one before it."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from random import Random
from typing import Protocol

from radix.simulation.meanings import Meaning

Words = dict[Meaning, str]


class Learner(Protocol):
    def learn(self, seen: Words, asked: list[Meaning]) -> Words:
        """Study `seen`, then give a word for every meaning in `asked`."""
        ...


@dataclass(frozen=True)
class Generation:
    number: int
    seen: Words  # what this learner was taught; empty for generation zero
    words: Words  # what it said for every meaning


def run_chain(
    start: Words,
    learner: Learner,
    generations: int,
    bottleneck: int,
    seed: int,
    on_generation: Callable[[Generation], None] | None = None,
) -> list[Generation]:
    """Pass `start` down `generations` learners.

    The bottleneck is how many words each learner is taught. Below the size
    of the language, every learner has to rebuild the words it never saw,
    and that rebuilding is what the chain is for. `on_generation` hears about
    each generation as soon as it exists, for progress on slow learners.
    """
    meanings = list(start)
    if not 0 < bottleneck <= len(meanings):
        raise ValueError(f"bottleneck must be 1 to {len(meanings)}, got {bottleneck}")
    rng = Random(seed)
    chain = [Generation(0, {}, dict(start))]
    for number in range(1, generations + 1):
        previous = chain[-1].words
        seen = {m: previous[m] for m in rng.sample(meanings, bottleneck)}
        words = learner.learn(seen, meanings)
        missing = [m for m in meanings if m not in words]
        if missing:
            raise ValueError(f"generation {number} gave no word for {missing[0]}")
        chain.append(Generation(number, seen, {m: words[m] for m in meanings}))
        if on_generation:
            on_generation(chain[-1])
    return chain
