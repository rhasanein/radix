"""Invented languages from a seed.

Every suffix is a consonant-vowel syllable drawn at random, so the study can
run on many languages and no result hangs on one lucky syllable. The seed
makes a language reproducible: a session stores its seed, and the language
can be rebuilt from it later.
"""

from __future__ import annotations

import random
from itertools import product

from radix.morphology.cells import FEATURES, UNMARKED
from radix.morphology.languages import AGGLUTINATIVE, FUSIONAL, Grouping, Language

CONSONANTS = "bdfgjklmnprstvz"
VOWELS = "aeiou"
SYLLABLES = tuple(c + v for c in CONSONANTS for v in VOWELS)


def make_syllables(rng: random.Random, count: int) -> list[str]:
    """`count` distinct syllables.

    The caller passes the random generator in, rather than this function
    calling `random` itself, so a test can fix the seed and get the same list.
    """
    if count > len(SYLLABLES):
        raise ValueError(f"only {len(SYLLABLES)} syllables, asked for {count}")
    return rng.sample(SYLLABLES, count)


def make_stems(rng: random.Random, count: int) -> list[str]:
    """`count` distinct consonant-vowel-consonant stems, like "dak"."""
    stems = [s + c for s in SYLLABLES for c in CONSONANTS]
    return rng.sample(stems, count)


def generate_languages(
    seed: int, groupings: dict[str, Grouping]
) -> dict[str, Language]:
    """One language per grouping, all drawn from the same seed.

    No two languages share a syllable, so a learner who sees both can't carry
    a suffix from one into the other.
    """
    rng = random.Random(seed)
    tables = {name: _empty_tables(groups) for name, groups in groupings.items()}
    slots = sum(
        1 for ts in tables.values() for t in ts for key in t if not _unmarked(key)
    )
    syllables = iter(make_syllables(rng, slots))
    for ts in tables.values():
        for table in ts:
            for key in table:
                table[key] = "" if _unmarked(key) else next(syllables)
    return {
        name: Language(name, groups, tuple(tables[name]))
        for name, groups in groupings.items()
    }


def generate_pair(seed: int) -> tuple[Language, Language]:
    """Language A (agglutinative) and Language B (fusional) for one seed."""
    languages = generate_languages(seed, {"A": AGGLUTINATIVE, "B": FUSIONAL})
    return languages["A"], languages["B"]


def _empty_tables(groups: Grouping) -> list[dict[tuple[str, ...], str]]:
    return [
        dict.fromkeys(product(*(FEATURES[feature] for feature in group)), "")
        for group in groups
    ]


def _unmarked(values: tuple[str, ...]) -> bool:
    """A group whose values are all unmarked gets no suffix: sg, present."""
    return all(value in UNMARKED for value in values)
