"""Reading words off a sentence, keeping the case each word's ending shows.

Case lives in the last vowel: ـُ or ـٌ is nominative, ـَ or ـً accusative,
ـِ or ـٍ genitive. Indefinite accusatives with tanween add an alif after the
last letter (خالدًا), so that alif is an ending, not part of the word.
"""

from __future__ import annotations

from radix.arabic import (
    ALEF,
    DAMMA,
    DAMMATAN,
    FATHA,
    FATHATAN,
    KASRA,
    KASRATAN,
    TATWEEL,
    is_mark,
    normalize,
    split_words,
)
from radix.syntax.models import Case, Token

_CASE_VOWELS = {
    DAMMA: Case.NOMINATIVE,
    DAMMATAN: Case.NOMINATIVE,
    FATHA: Case.ACCUSATIVE,
    FATHATAN: Case.ACCUSATIVE,
    KASRA: Case.GENITIVE,
    KASRATAN: Case.GENITIVE,
}


def tokenize(sentence: str) -> list[Token]:
    return [read_word(word) for word in split_words(sentence)]


def read_word(word: str) -> Token:
    letters = _letters(word)
    tanween_alif = (
        len(letters) >= 2
        and letters[-1][0] == ALEF
        and FATHATAN in letters[-2][1] + letters[-1][1]
    )
    if tanween_alif:
        stem = "".join(letter + marks for letter, marks in letters[:-1])
        return Token(word, normalize(stem), Case.ACCUSATIVE)

    last_marks = letters[-1][1] if letters else ""
    ending = next((_CASE_VOWELS[m] for m in last_marks if m in _CASE_VOWELS), None)
    return Token(word, normalize(word), ending)


def _letters(word: str) -> list[tuple[str, str]]:
    """Pair each letter with the marks written on it."""
    letters: list[tuple[str, str]] = []
    for ch in word:
        if is_mark(ch) and letters:
            letter, marks = letters[-1]
            letters[-1] = (letter, marks + ch)
        elif ch != TATWEEL:
            letters.append((ch, ""))
    return letters
