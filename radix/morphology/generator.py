"""Invented languages from a seed.

Every suffix is a consonant-vowel syllable drawn at random, so the study can
run on many languages and no result hangs on one lucky syllable. The seed
makes a language reproducible: a session stores its seed, and the language
can be rebuilt from it later.
"""

from __future__ import annotations

import random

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
