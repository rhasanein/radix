"""A transmission chain: each learner is taught by the one before it."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from random import Random
from typing import Protocol

from radix.simulation.meanings import Meaning

Words = dict[Meaning, str]


class LearnerError(RuntimeError):
    """A learner gave nothing usable. `answer` is what it did say, if anything."""

    def __init__(self, reason: str, answer: str | None = None):
        super().__init__(reason)
        self.answer = answer


class Learner(Protocol):
    def learn(self, seen: Words, asked: list[Meaning]) -> Words:
        """Study `seen`, then give a word for every meaning in `asked`.

        Raises LearnerError if it can't."""
        ...


@dataclass(frozen=True)
class Generation:
    number: int
    seen: Words  # what this learner was taught; empty for generation zero
    words: Words  # what it said for every meaning


def pass_down(
    start: Words,
    learner: Learner,
    generations: int,
    bottleneck: int,
    seed: int,
    done: Sequence[Generation] = (),
) -> Iterator[Generation]:
    """Pass `start` down `generations` learners, yielding each as it exists.

    The bottleneck is how many words each learner is taught. Below the size
    of the language, every learner has to rebuild the words it never saw,
    and that rebuilding is what the chain is for. Generations come out one at
    a time, so a caller can save each before the next learner is asked, and a
    learner that fails costs nothing that came before it.

    `done` is what an earlier run of the same chain already finished. Those
    generations are not asked for or yielded again, but their draws are made
    again, so the seed deals the rest of the chain the same words it would
    have dealt without the interruption.
    """
    meanings = list(start)
    if not 0 < bottleneck <= len(meanings):
        raise ValueError(f"bottleneck must be 1 to {len(meanings)}, got {bottleneck}")
    rng = Random(seed)
    current = Generation(0, {}, dict(start))
    if not done:
        yield current
    elif done[0] != current:
        raise ValueError("the saved chain starts from a different language")
    for number in range(1, generations + 1):
        seen = {m: current.words[m] for m in rng.sample(meanings, bottleneck)}
        if number < len(done):
            current = done[number]
            if current.seen != seen:
                raise ValueError(f"saved generation {number} was taught other words")
            continue
        words = learner.learn(seen, meanings)
        missing = [m for m in meanings if m not in words]
        if missing:
            raise ValueError(f"generation {number} gave no word for {missing[0]}")
        current = Generation(number, seen, {m: words[m] for m in meanings})
        yield current


def run_chain(
    start: Words, learner: Learner, generations: int, bottleneck: int, seed: int
) -> list[Generation]:
    """The whole chain at once, for a learner that can't fail halfway."""
    return list(pass_down(start, learner, generations, bottleneck, seed))
