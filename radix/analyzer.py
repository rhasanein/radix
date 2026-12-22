"""Taking a word apart into a root and a pattern: مكتوب is كتب in مC1C2وC3.

The roots and patterns are in data/roots.json, apart from the words the parser
looks up in data/lexicon.json. The parser does not use this yet; it still finds
every word by its spelling.
"""

import json
import re
from functools import cache
from pathlib import Path

from radix.arabic import normalize, split_words

ROOTS_PATH = Path(__file__).parent / "data" / "roots.json"

# A template is a string like "مC1C2وC3": C1/C2/C3 are root-letter slots,
# every other character is a fixed letter that must appear in that spot.
_SLOT = re.compile(r"C[123]|.")


def load_roots(path=ROOTS_PATH):
    """Read roots and patterns, or raise ValueError naming what is wrong.

    A file without them would not fail by itself: every word would just come
    back with no analysis, which looks like an answer.
    """
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    for key in ("roots", "patterns"):
        if not data.get(key):
            raise ValueError(f"{path} has no {key}")
    for root in data["roots"]:
        if len(normalize(root)) != 3:
            raise ValueError(f"{root} is not a root of three letters")
    for template in data["patterns"]:
        slots = [part for part in _parse(template) if part.startswith("C")]
        if sorted(set(slots)) != ["C1", "C2", "C3"]:
            raise ValueError(f"{template} does not use C1, C2 and C3")
    return data


@cache
def _default_roots():
    return load_roots()


def _parse(template):
    return _SLOT.findall(template)


def _match(letters, template):
    """Return the root (a string) if `letters` fits `template`, else None."""
    parts = _parse(template)

    # 1. Length: same number of letters.
    if len(letters) != len(parts):
        return None

    slots = {}
    for letter, part in zip(letters, parts):
        if part in ("C1", "C2", "C3"):
            # 3. Collect the root letter for this slot. If a slot repeats,
            #    it must be filled by the same letter each time.
            if slots.setdefault(part, letter) != letter:
                return None
        elif letter != part:
            # 2. Fixed letters must sit in the same spots.
            return None

    if len(slots) != 3:
        return None
    return slots["C1"] + slots["C2"] + slots["C3"]


def analyze(word, lexicon=None, require_root=False):
    """Return every possible analysis of `word` as a list of dicts.

    Each analysis looks like:
        {"pattern": "مC1C2وC3", "root": "كتب", "root_in_lexicon": True}

    The root is spelled the way words are looked up, so أكل comes back as اكل.

    One word can fit several patterns, so the result is a list (empty if
    nothing fits). With require_root=True, analyses whose root is not in the
    lexicon are dropped, which weeds out nonsense matches.
    """
    if lexicon is None:
        lexicon = _default_roots()

    # Normalise like the tokenizer does (strip diacritics and punctuation).
    tokens = split_words(normalize(word))
    if len(tokens) != 1:
        return []
    letters = tokens[0]

    known_roots = {normalize(root) for root in lexicon.get("roots", [])}

    analyses = []
    for template in lexicon.get("patterns", []):
        root = _match(letters, template)
        if root is None:
            continue
        in_lexicon = root in known_roots
        if require_root and not in_lexicon:
            continue
        analyses.append(
            {"pattern": template, "root": root, "root_in_lexicon": in_lexicon}
        )
    return analyses
