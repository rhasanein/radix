"""Claude as a learner in a chain.

Each generation is one call: Claude is shown the words it was taught, then
asked for a word for every meaning. It is not told the language has parts,
or how many; whatever structure it keeps or invents is the result.

Calls cost money, billed by the Claude API (not a claude.ai plan). Run
`python -m radix chain --estimate` first to see what a run would cost.
"""

from __future__ import annotations

import json
from typing import Any

from radix.simulation.chain import Words
from radix.simulation.meanings import Meaning

SYSTEM = (
    "You are taking part in a language-learning study. You will see words "
    "from a language nobody speaks, each with its meaning. Study them, then "
    "give the word for each meaning you are asked about. Some of those "
    "meanings you will not have seen; give your best guess for them. Answer "
    "with words of the language only."
)

SCHEMA = {
    "type": "object",
    "properties": {
        "words": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "meaning": {"type": "string"},
                    "word": {"type": "string"},
                },
                "required": ["meaning", "word"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["words"],
    "additionalProperties": False,
}

# Dollars per million tokens, input and output, from Anthropic's price list
# (December 2026). Thinking tokens are billed as output.
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-opus-5-5": (4.00, 20.00),
}

# Models whose refusals can be retried on another model inside the same call.
_FALLBACK_MODELS = {"claude-sonnet-5-5", "claude-opus-5-5"}

# A generation with 24 words taught and 48 asked, measured roughly.
TOKENS_PER_CALL = (1_200, 2_000)


class ClaudeLearner:
    def __init__(self, model: str, effort: str = "medium", client: Any = None):
        if client is None:
            import anthropic  # only needed for real runs: pip install anthropic

            client = anthropic.Anthropic()
        self.model = model
        self.effort = effort
        self.client = client
        self.usage: list[tuple[int, int]] = []  # input and output tokens per call

    def learn(self, seen: Words, asked: list[Meaning]) -> Words:
        options: dict[str, Any] = {}
        if self.model in _FALLBACK_MODELS:
            options = {
                "betas": ["server-side-fallback-2026-07-01"],
                "fallbacks": "default",
            }
        response = self.client.beta.messages.create(
            model=self.model,
            max_tokens=16_000,
            system=SYSTEM,
            messages=[{"role": "user", "content": prompt(seen, asked)}],
            output_config={
                "effort": self.effort,
                "format": {"type": "json_schema", "schema": SCHEMA},
            },
            **options,
        )
        if response.stop_reason != "end_turn":
            raise RuntimeError(f"{self.model} stopped early: {response.stop_reason}")
        self.usage.append((response.usage.input_tokens, response.usage.output_tokens))
        text = next(block.text for block in response.content if block.type == "text")
        return parse(json.loads(text), asked)

    @property
    def cost(self) -> float:
        """Dollars spent so far, from the token counts the API reported."""
        return sum(_price(self.model, i, o) for i, o in self.usage)


def prompt(seen: Words, asked: list[Meaning]) -> str:
    taught = "\n".join(f"{m.describe()}: {word}" for m, word in seen.items())
    questions = "\n".join(m.describe() for m in asked)
    return (
        f"Words you have learned:\n\n{taught}\n\n"
        f"Give the word for each of these meanings:\n\n{questions}"
    )


def parse(answer: dict, asked: list[Meaning]) -> Words:
    said = {item["meaning"].strip(): item["word"].strip() for item in answer["words"]}
    missing = [m.describe() for m in asked if m.describe() not in said]
    if missing:
        raise ValueError(f"no word for {missing[0]!r}")
    return {m: said[m.describe()] for m in asked}


def estimate(model: str, calls: int) -> float:
    """Rough dollars for `calls` generations, before anything is spent."""
    return calls * _price(model, *TOKENS_PER_CALL)


def _price(model: str, input_tokens: int, output_tokens: int) -> float:
    if model not in PRICES:
        raise ValueError(f"no price for {model}; known: {', '.join(PRICES)}")
    per_input, per_output = PRICES[model]
    return (input_tokens * per_input + output_tokens * per_output) / 1_000_000
