"""Stage 1: an Arabic sentence in, a Lisp form out.

The parser decides who did what; this stage only writes it down:

    ضربت موسى سلمى  ->  (hit :agent salma :patient musa)

A sentence can also be reported. قال takes a speaker and then a whole
sentence, which is compiled the same way and becomes the message:

    قال موسى ضربت سلمى عيسى
    ->  (say :agent musa :message (hit :agent salma :patient isa))

The message can itself start with قال, so reports nest as deep as they go.

A sentence the parser cannot settle, ambiguous or ungrammatical, does not
compile. The compiler would rather stop than guess at the meaning.
"""

from __future__ import annotations

from radix.arabic import TA, split_words
from radix.compiler.to_javascript import MAX_DEPTH
from radix.syntax import parse
from radix.syntax.lexicon import default_lexicon
from radix.syntax.models import Gender
from radix.syntax.tokens import read_word

SAY = "قال"


def to_lisp(sentence: str) -> str:
    return _sentence(split_words(sentence), 1)


def _sentence(words: list[str], depth: int) -> str:
    if depth > MAX_DEPTH:  # as deep as stage 2 will read
        raise ValueError(f"reports nest more than {MAX_DEPTH - 1} deep")
    if words and read_word(words[0]).bare in (SAY, SAY + TA):
        return _report(words, depth)
    return _clause(" ".join(words))


def _report(words: list[str], depth: int) -> str:
    """قال, a speaker, then the sentence they said."""
    verb = read_word(words[0]).bare
    if len(words) < 3:
        raise ValueError(f"{verb} needs a speaker and a sentence")

    found = default_lexicon().noun(read_word(words[1]).bare)
    if found is None:
        raise ValueError(f"unknown word: {words[1]}")
    speaker = found[0]
    # The same hard half of agreement the parser uses: a ت on the verb
    # cannot have a masculine subject.
    if verb.endswith(TA) and speaker.gender is Gender.MASCULINE:
        raise ValueError(f"{verb} needs a feminine speaker, but {words[1]} is not")

    message = _sentence(words[2:], depth + 1)
    return f"(say :agent {speaker.gloss} :message {message})"


def _clause(sentence: str) -> str:
    result = parse(sentence)
    if result.best is None:
        raise ValueError(f"cannot compile a sentence that is {result.status.value}")
    verb = result.sentence.verb.verb.gloss
    agent, patient = result.best.subject.noun.gloss, result.best.object.noun.gloss
    return f"({verb} :agent {agent} :patient {patient})"
