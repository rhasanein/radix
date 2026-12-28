"""Writes sentences.txt, the balanced list: python experiments/balanced/make_list.py

In a sentence that starts with the verb, case, agreement and common sense can
each point to the first noun, point to the second, or say nothing. That is 27
combinations, and the list has up to 20 sentences of each. Nothing here asks a
model anything: the list is fixed before there is an answer to look at.
"""

from __future__ import annotations

from collections import Counter
from itertools import permutations, product
from pathlib import Path
from random import Random

from radix.arabic import DAMMA, DAMMATAN, FATHA, FATHATAN, TA
from radix.syntax import parse
from radix.syntax.lexicon import default_lexicon
from radix.syntax.models import Noun, Parse, Stance

CLUES = ("case", "agreement", "semantics")
POINTS = ("first", "second", "nothing")
EACH = 20
LIST = Path(__file__).parent / "sentences.txt"

# These end in a long vowel, so their case never shows, in writing or in speech.
FIXED = {"موسى", "عيسى", "سلمى", "ليلى"}


def spell(noun: Noun, role: str | None) -> str:
    """The noun with its ending written, if it has one and there is a role."""
    if role is None or noun.word in FIXED:
        return noun.word
    if role == "doer":
        return noun.word + (DAMMATAN if noun.tanween else DAMMA)
    return noun.word + (FATHATAN + "ا" if noun.tanween else FATHA)


def points(parsed: Parse, clue: str) -> str | None:
    """Which noun the clue makes the doer. None if it is against both."""
    first, second = (r.verdict(clue) for r in parsed.readings)
    against = [v.stance is Stance.OPPOSES for v in (first, second)]
    if all(against):
        return None
    return {(False, True): "first", (True, False): "second"}.get(
        tuple(against), "nothing"
    )


def candidates() -> dict[tuple[str, ...], list[tuple[str, tuple[str, ...]]]]:
    """Every sentence that can be used, by where its three clues point."""
    lexicon = default_lexicon()
    cells = {cell: [] for cell in product(POINTS, repeat=len(CLUES))}
    for verb, nouns, ending, roles in product(
        lexicon.verbs,
        permutations(lexicon.nouns, 2),
        ("", TA),
        ((None, None), ("doer", "receiver"), ("receiver", "doer")),
    ):
        # A lion can hit, whatever the lexicon says, so it is left out.
        if verb.gloss == "hit" and "lion" in [n.gloss for n in nouns]:
            continue
        # خالد and زيد always get their ending, so it is never in doubt
        # whether a missing alif means something.
        if roles == (None, None) and any(n.tanween for n in nouns):
            continue
        # no ending to write: the same sentence as the one with no roles
        if roles != (None, None) and all(n.word in FIXED for n in nouns):
            continue
        words = [verb.word + ending, *map(spell, nouns, roles)]
        parsed = parse(" ".join(words))
        cell = tuple(points(parsed, clue) for clue in CLUES)
        if parsed.best is None or None in cell:
            continue
        cells[cell].append((" ".join(words), (verb.gloss, *(n.gloss for n in nouns))))
    return cells


def choose(sentences: list, used: Counter, random: Random) -> list[str]:
    """Up to EACH of them, taking the words used least so far."""
    left, chosen = sorted(sentences), []
    random.shuffle(left)
    here: Counter = Counter()
    while left and len(chosen) < EACH:
        best = min(left, key=lambda s: [sum(c[w] for w in s[1]) for c in (here, used)])
        left.remove(best)
        chosen.append(best[0])
        here.update(best[1])
        used.update(best[1])
    return chosen


def make_list(seed: int = 0) -> str:
    random, used = Random(seed), Counter()
    lines = []
    for cell, sentences in candidates().items():
        lines.append("# " + ", ".join(f"{c}: {p}" for c, p in zip(CLUES, cell)))
        lines += choose(sentences, used, random)
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    LIST.write_text(make_list(), encoding="utf-8")
