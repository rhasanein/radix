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
    fallback_options,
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

    def read(self, sentence: str, nouns: list[str]) -> Answer:
        """Say who did it and to whom. `nouns` are in the order written.

        Raises LabError if there is no usable answer."""


class FirstNounReader:
    """Says the first noun did it, whatever the grammar says."""

    name = "first-noun"
    effort = None
    cost = 0.0

    def read(self, sentence: str, nouns: list[str]) -> Answer:
        first, second = nouns
        return Answer(first, second, self.name)


class ClaudeReader:
    def __init__(self, model: str, effort: str = "medium", client: Any = None):
        check_model(model)
        self.name = model
        self.effort = effort
        self.client = client or new_client()
        self.cost = 0.0

    def read(self, sentence: str, nouns: list[str]) -> Answer:
        try:
            response = self.client.beta.messages.create(
                model=self.name,
                max_tokens=16_000,
                messages=[{"role": "user", "content": question(sentence, nouns)}],
                output_config={
                    "effort": self.effort,
                    "format": {"type": "json_schema", "schema": _schema(nouns)},
                },
                **fallback_options(self.name),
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


def question(sentence: str, nouns: list[str]) -> str:
    """What the model is asked. The choices are in alphabetical order, so
    their order says nothing about the sentence."""
    choices = ", ".join(sorted(nouns))
    return (
        f"{sentence}\n\n"
        "In this sentence, who or what did the action, and who or what was it "
        f"done to? The choices are {choices}. Answer {UNCLEAR} for both if the "
        "sentence doesn't settle it."
    )


def _schema(nouns: list[str]) -> dict:
    choice = {"type": "string", "enum": [*sorted(nouns), UNCLEAR]}
    return {
        "type": "object",
        "properties": {"doer": choice, "receiver": choice},
        "required": ["doer", "receiver"],
        "additionalProperties": False,
    }
