"""The compiler as a tool: the right answer, in a shape an agent can use.

An agent calls a tool with text and reads text back, so a bad sentence can't
be an exception that stops the program. It comes back as an "error" the agent
can read, fix and try again.
"""

from __future__ import annotations

from radix.compiler.run import PAST
from radix.syntax import RANKING, ParseError, parse
from radix.syntax.models import NounUse, Parse, Reading


def who_did_what(sentence: str) -> dict:
    """Who did it, to whom, and which clue decided.

    `against` lists the clues that pointed the other way. When it is empty the
    sentence is easy: any one clue is enough. When it isn't, a reader who goes
    by the wrong clue gives the wrong answer.

    `decided_by` is only the first clue to settle it. `enough_alone` lists every
    clue that gives the same answer with the others switched off, so a right
    answer to ساعدت موسى فاطمةُ isn't put down to case when the ت says it too.
    """
    try:
        result = parse(sentence)
    except ParseError as e:
        return {"sentence": sentence, "error": str(e)}
    best = result.best
    return {
        "sentence": sentence,
        "nouns": [n.noun.gloss for n in result.sentence.nouns],
        "status": result.status.value,
        "doer": best.subject.noun.gloss if best else None,
        "receiver": best.object.noun.gloss if best else None,
        "decided_by": result.decided_by,
        "against": best.conflicts if best else [],
        "enough_alone": _enough_alone(result),
        "english": english(result.sentence.verb.verb.gloss, best) if best else None,
    }


def _enough_alone(result: Parse) -> list[str]:
    if result.best is None:
        return []
    alone = {clue: parse(result.sentence.text, [clue]).best for clue in RANKING}
    return [c for c, r in alone.items() if r and r.subject == result.best.subject]


def english(verb: str, reading: Reading) -> str:
    """The same event in English, where word order alone says who did it."""
    doer, receiver = _named(reading.subject), _named(reading.object)
    sentence = f"{doer} {PAST.get(verb, verb)} {receiver}."
    return sentence[0].upper() + sentence[1:]


def _named(use: NounUse) -> str:
    gloss = use.noun.gloss
    return gloss.capitalize() if use.noun.human else f"the {gloss}"
