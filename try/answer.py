"""What the page asks the compiler. This runs in the visitor's browser."""

from __future__ import annotations

import json

from radix.compiler import to_javascript
from radix.lab.tools import english
from radix.syntax import RANKING, parse


def look(sentence: str, clues: list[str]) -> str:
    """Parse with only these clues switched on; JSON, for the page to draw."""
    try:
        result = parse(sentence, [c for c in RANKING if c in clues])
    except ValueError as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)
    found = result.to_dict()
    verb = result.sentence.verb.verb.gloss
    for shown, reading in zip(found["readings"], result.readings, strict=True):
        shown["english"] = english(verb, reading)
    found["program"] = None
    if result.best:
        doer, receiver = (
            use.noun.gloss for use in (result.best.subject, result.best.object)
        )
        found["program"] = to_javascript(f"({verb} :agent {doer} :patient {receiver})")
    return json.dumps(found, ensure_ascii=False)
