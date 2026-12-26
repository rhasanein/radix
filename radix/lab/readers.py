"""Who is being tested: anything that reads a sentence and says who did what.

`FirstNounReader` is free and always wrong in the same way, so it shows what
guessing looks like. `ClaudeReader` asks a Claude model, one fresh call per
sentence, and tells it nothing about the clues or the right answer.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Protocol

from radix.claude import (
    answered_by,
    api_errors,
    check_model,
    final_text,
    new_client,
    price_of,
)

UNCLEAR = "unclear"


class LabError(RuntimeError):
    """The lab could not do what it was asked. The message says why."""


@dataclass(frozen=True)
class Answer:
    doer: str  # a noun's gloss, or UNCLEAR
    receiver: str
    answered_by: str


class Reader(Protocol):
    name: str
    effort: str | None
    cost: float  # dollars so far

    def read(self, sentence: str, nouns: list[str], choices: list[str]) -> Answer:
        """Say who did it and to whom. `nouns` are in the order written, and
        `choices` are the same two in the order to offer them.

        Raises LabError if there is no usable answer."""


class FirstNounReader:
    """Says the first noun did it, whatever the grammar says."""

    name = "first-noun"
    effort = None
    cost = 0.0

    def read(self, sentence: str, nouns: list[str], choices: list[str]) -> Answer:
        first, second = nouns
        return Answer(first, second, self.name)


class ClaudeReader:
    def __init__(self, model: str, effort: str = "medium", client: Any = None):
        check_model(model)
        self.name = model
        self.effort = effort
        self.client = client or new_client()
        self.cost = 0.0

    def read(self, sentence: str, nouns: list[str], choices: list[str]) -> Answer:
        try:
            response = self.client.beta.messages.create(
                model=self.name,
                max_tokens=16_000,
                messages=[{"role": "user", "content": question(sentence, choices)}],
                output_config={
                    "effort": self.effort,
                    "format": {"type": "json_schema", "schema": _schema(choices)},
                },
            )
        except api_errors() as e:
            raise LabError(f"the call to {self.name} failed: {e}") from e
        self.cost += price_of(self.name, response.usage)
        # anything but end_turn may be half an answer that still looks whole
        if response.stop_reason != "end_turn":
            raise LabError(f"{self.name} stopped early: {response.stop_reason}")
        text = final_text(response.content)
        try:
            said = json.loads(text)
            doer, receiver = said["doer"], said["receiver"]
        except (ValueError, KeyError, TypeError) as e:
            raise LabError(f"{self.name} gave no answer: {text!r}") from e
        return Answer(doer, receiver, answered_by(response))


def question(sentence: str, choices: list[str]) -> str:
    """What the model is asked.

    It is told that the two nouns are two, and that one acted on the other.
    The compiler takes that for granted, but Arabic doesn't: without vowels
    ضربت موسى سلمى can also be "I hit Musa Salma", one person's full name, and
    a model that read it that way would be marked wrong for a fair answer.

    A model can lean towards the first choice or the last, so whoever asks
    offers them both ways round (see `Notebook.ask`).
    """
    one, other = choices
    return (
        f"{sentence}\n\n"
        f"This sentence is about {one} and {other}, and one of them did something "
        "to the other. Who or what did it, and who or what was it done to? Answer "
        f"{UNCLEAR} for both if the sentence doesn't settle it."
    )


def _schema(choices: list[str]) -> dict:
    choice = {"type": "string", "enum": [*choices, UNCLEAR]}
    return {
        "type": "object",
        "properties": {"doer": choice, "receiver": choice},
        "required": ["doer", "receiver"],
        "additionalProperties": False,
    }
