"""Arabic letters and marks, and the spelling every lookup goes through."""

from __future__ import annotations

import re
import unicodedata

FATHATAN = "ً"
DAMMATAN = "ٌ"
KASRATAN = "ٍ"
FATHA = "َ"
DAMMA = "ُ"
KASRA = "ِ"
SHADDA = "ّ"
SUKUN = "ْ"
TATWEEL = "ـ"
ALEF = "ا"
TA = "ت"

# Short vowels, tanween, shadda, sukun and the rest of U+064B-U+065F, plus
# the superscript alef. None of them is a letter.
_MARKS = re.compile("[ً-ٰٟ]")
_ALEF_SEATS = str.maketrans({"أ": ALEF, "إ": ALEF, "آ": ALEF})


def is_mark(ch: str) -> bool:
    return bool(_MARKS.fullmatch(ch))


def strip_marks(text: str) -> str:
    return _MARKS.sub("", text)


def normalize(word: str) -> str:
    """The spelling a word is looked up by: no marks, no tatweel, one alef.

    Hamza seated on an alef (أ إ آ) is written as a plain alef, since people
    often type اكل for أكل.
    """
    return strip_marks(word).replace(TATWEEL, "").translate(_ALEF_SEATS)


def split_words(text: str) -> list[str]:
    """Split on whitespace and punctuation, Arabic (، ؛ ؟) and Latin alike."""
    spaced = "".join(" " if unicodedata.category(ch)[0] == "P" else ch for ch in text)
    return spaced.split()
