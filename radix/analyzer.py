import json
import re
from pathlib import Path

from radix.arabic import normalize, split_words

_LEXICON_PATH = Path(__file__).parent / "data" / "lexicon.json"

# A template is a string like "مC1C2وC3": C1/C2/C3 are root-letter slots,
# every other character is a fixed letter that must appear in that spot.
_SLOT = re.compile(r"C[123]|.")


def load_lexicon(path=_LEXICON_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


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

    One word can fit several patterns, so the result is a list (empty if
    nothing fits). With require_root=True, analyses whose root is not in the
    lexicon are dropped, which weeds out nonsense matches.
    """
    if lexicon is None:
        lexicon = load_lexicon()

    # Normalise like the tokenizer does (strip diacritics and punctuation).
    tokens = split_words(normalize(word))
    if len(tokens) != 1:
        return []
    letters = tokens[0]

    known_roots = set(lexicon.get("roots", []))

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
