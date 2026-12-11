import re
import unicodedata

# Arabic short-vowel marks and related diacritics:
# U+064B-U+065F (tanween, fatha, damma, kasra, shadda, sukun, ...)
# U+0670 (superscript alef)
_DIACRITICS = re.compile("[\u064b-\u065f\u0670]")


def tokenize(text):
    """Split a sentence into words, ready for lexicon lookup.

    - Splits on whitespace.
    - Removes punctuation (Arabic marks like ، ؛ ؟ as well as Latin ones),
      so marks never stick to a word.
    - Removes diacritics, so كَتَبَ and كتب become the same word.
    """
    text = _DIACRITICS.sub("", text)
    text = "".join(
        " " if unicodedata.category(ch).startswith("P") else ch for ch in text
    )
    return text.split()
