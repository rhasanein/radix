"""Stage 1: an Arabic sentence in, a Lisp form out.

The parser decides who did what; this stage only writes it down:

    ضربت موسى سلمى  ->  (hit :agent salma :patient musa)

A sentence the parser cannot settle, ambiguous or ungrammatical, does not
compile. The compiler would rather stop than guess at the meaning.
"""

from __future__ import annotations

from radix.syntax import parse


def to_lisp(sentence: str) -> str:
    result = parse(sentence)
    if result.best is None:
        raise ValueError(f"cannot compile a sentence that is {result.status.value}")
    verb = result.sentence.verb.verb.gloss
    agent, patient = result.best.subject.noun.gloss, result.best.object.noun.gloss
    return f"({verb} :agent {agent} :patient {patient})"
