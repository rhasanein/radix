"""Stage 2: a Lisp form in, one JavaScript call out.

The form is the one stage 1 writes, a verb followed by keyword/value pairs:

    (hit :agent salma :patient musa)  ->  hit({agent: salma, patient: musa});

The keywords become the keys of one object argument, so each role keeps its
name in JavaScript and the order it was written in stops mattering, the same
way it stops mattering in the Arabic. Values are bare identifiers: whatever
runs the output defines `hit`, `salma` and `musa`.
"""

from __future__ import annotations

import re

_IDENTIFIER = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*")

# A token is a parenthesis or a run of anything that is not a parenthesis
# or whitespace, so "(hit :agent salma)" splits the same with or without
# spaces next to the parentheses.
_TOKEN = re.compile(r"[()]|[^\s()]+")


def tokenize(lisp: str) -> list[str]:
    """Split a form into parentheses and words, dropping the whitespace."""
    return _TOKEN.findall(lisp)


def parse_form(lisp: str) -> tuple[str, dict[str, str]]:
    """Split `(name :key value ...)` into the name and its arguments, in order.

    Raises ValueError for anything that is not a flat form of identifiers.
    """
    text = lisp.strip()
    if not (text.startswith("(") and text.endswith(")")):
        raise ValueError(f"not a form: {lisp!r}")

    pieces = text[1:-1].split()
    if not pieces:
        raise ValueError("empty form")
    name, rest = pieces[0], pieces[1:]
    if len(rest) % 2:
        raise ValueError(f"keyword without a value in {lisp!r}")

    args: dict[str, str] = {}
    for i in range(0, len(rest), 2):
        key, value = rest[i], rest[i + 1]
        if not key.startswith(":"):
            raise ValueError(f"expected a keyword, got {key!r}")
        label = key[1:]
        if label in args:
            raise ValueError(f"keyword :{label} given twice")
        args[label] = value

    for word in (name, *args, *args.values()):
        if not _IDENTIFIER.fullmatch(word):
            raise ValueError(f"not a JavaScript identifier: {word!r}")
    return name, args


def to_javascript(lisp: str) -> str:
    """Compile one Lisp form into one JavaScript statement."""
    name, args = parse_form(lisp)
    fields = ", ".join(f"{label}: {value}" for label, value in args.items())
    return f"{name}({{{fields}}});"
