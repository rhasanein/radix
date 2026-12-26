"""The lab's notebook: every answer, marked by the compiler, and the counts.

The marking and the counting are done here, in code. An agent that reads the
notebook can be wrong about what the numbers mean, but not about the numbers.
"""

from __future__ import annotations

from collections.abc import Callable
from random import Random

from radix.arabic import normalize
from radix.lab.readers import UNCLEAR, LabError, Reader
from radix.lab.tools import who_did_what

LANGUAGES = ("arabic", "english")


def answer_key(sentence: str) -> dict:
    """What the compiler says, or LabError if no answer could be marked by it."""
    key = who_did_what(sentence)
    if "error" in key:
        raise LabError(f"{sentence}: {key['error']}")
    if len(set(key["nouns"])) < 2:
        raise LabError(f"{sentence}: the two nouns must be different")
    return key


class Notebook:
    """`save`, if given, is called with each answer as soon as there is one.
    `answers` are the ones an earlier run already has."""

    def __init__(
        self,
        reader: Reader,
        save: Callable[[dict], None] | None = None,
        answers: list[dict] | None = None,
    ):
        self.reader = reader
        self.answers = list(answers or [])
        self._save = save

    def ask(self, sentence: str, language: str = "arabic") -> dict:
        """Ask the reader who did it, mark the answer, and write it down.

        In English the reader gets the English twin of the Arabic sentence:
        the same event, told by word order alone. A model that misses the twin
        too has not shown that the Arabic grammar was the hard part.

        Asking again offers the two choices the other way round.

        A question the reader refused is written down as well, with `failed`
        saying why and `right` left empty. Dropping it would hide that some
        questions get no answer, and those may be the hard ones.
        """
        if language not in LANGUAGES:
            raise LabError(f"language must be arabic or english, not {language}")
        key = answer_key(sentence)
        doer, receiver = key["doer"] or UNCLEAR, key["receiver"] or UNCLEAR
        asked, nouns = sentence, key["nouns"]
        if language == "english":
            if key["english"] is None:
                raise LabError(
                    f"no English twin: the sentence is {key['status']}, so there"
                    " is no answer to translate"
                )
            asked, nouns = key["english"], [doer, receiver]

        choices = _choices(sentence, nouns, self.times_asked(sentence, language))
        answer = self.reader.read(asked, nouns, choices)
        record = {
            "sentence": sentence,
            "language": language,
            "asked": asked,
            "choices": choices,
            "said_doer": answer.doer,
            "said_receiver": answer.receiver,
            "doer": doer,
            "receiver": receiver,
            "right": None
            if answer.failed
            else (answer.doer, answer.receiver) == (doer, receiver),
            "failed": answer.failed,
            "decided_by": key["decided_by"],
            "against": key["against"],
            "enough_alone": key["enough_alone"],
            "first_noun": nouns[0],
            "model": self.reader.name,
            "answered_by": answer.answered_by,
            "effort": self.reader.effort,
            "prompt": answer.prompt,
            "input_tokens": answer.input_tokens,
            "output_tokens": answer.output_tokens,
        }
        self.answers.append(record)
        if self._save:
            self._save(record)
        return record

    def times_asked(self, sentence: str, language: str) -> int:
        return sum(
            (a["sentence"], a["language"]) == (sentence, language) for a in self.answers
        )

    def score(self) -> dict:
        """Right answers out of all answers, by the clue that decided.

        `clues` is "agree" when no clue pointed the other way and "disagree"
        when one did. The two are kept apart because only the second kind can
        tell reading the grammar from a lucky guess. A sentence decided by
        nothing has no answer, and "unclear" is the right thing to say.

        Questions that got no answer are counted apart, in `no_answer`.
        """
        answers = [a for a in self.answers if not a["failed"]]
        rows: dict[tuple, dict] = {}
        for a in answers:
            decided = a["decided_by"] or "nothing"
            clues = "disagree" if a["against"] else "agree"
            if not a["decided_by"]:
                clues = "-"
            row = rows.setdefault(
                (decided, clues),
                {
                    "decided_by": decided,
                    "clues": clues,
                    **{lang: {"right": 0, "asked": 0} for lang in LANGUAGES},
                },
            )
            row[a["language"]]["asked"] += 1
            row[a["language"]]["right"] += a["right"]

        missed = [a for a in answers if a["language"] == "arabic" and not a["right"]]
        repeats: dict[tuple, list] = {}
        for a in answers:
            said = (a["said_doer"], a["said_receiver"])
            repeats.setdefault((a["sentence"], a["language"]), []).append(said)
        again = [said for said in repeats.values() if len(said) > 1]
        return {
            "rows": [rows[key] for key in sorted(rows)],
            "arabic_mistakes": len(missed),
            "mistakes_naming_the_first_noun": sum(
                a["said_doer"] == a["first_noun"] for a in missed
            ),
            "asked_more_than_once": len(again),
            "changed_its_answer": sum(len(set(said)) > 1 for said in again),
            "no_answer": len(self.answers) - len(answers),
        }


def _choices(sentence: str, nouns: list[str], times_asked: int) -> list[str]:
    """The two nouns in the order to offer them, the other way round each time.

    Which way comes first is a coin toss, made from the sentence so that a run
    can be repeated. It is made without the vowels: a sentence and the same one
    with its endings written start the same way, and so does the English twin.
    """
    choices = sorted(nouns)
    if (Random(normalize(sentence)).randrange(2) + times_asked) % 2:
        choices.reverse()
    return choices


def table(score: dict) -> str:
    """The score, for a person to read."""
    lines = [f"{'decided by':<12}{'clues':<10}{'arabic':>8}{'english':>9}"]
    for row in score["rows"]:
        arabic, english = (
            f"{row[lang]['right']}/{row[lang]['asked']}" if row[lang]["asked"] else "-"
            for lang in LANGUAGES
        )
        lines.append(
            f"{row['decided_by']:<12}{row['clues']:<10}{arabic:>8}{english:>9}"
        )
    if score["arabic_mistakes"]:
        lines.append(
            f"{score['mistakes_naming_the_first_noun']} of the"
            f" {score['arabic_mistakes']} arabic mistakes named the first noun"
        )
    if score["asked_more_than_once"]:
        lines.append(
            f"{score['changed_its_answer']} of {score['asked_more_than_once']}"
            " questions asked again got a different answer"
        )
    if score["no_answer"]:
        lines.append(f"{score['no_answer']} got no answer, and are not counted above")
    return "\n".join(lines)
