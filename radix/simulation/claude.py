"""Claude as a learner in a chain.

Each generation is one call: Claude is shown the words it was taught, then
asked for a word for every meaning. It is not told the language has parts,
or how many; whatever structure it keeps or invents is the result.

Calls cost money, billed by the Claude API (not a claude.ai plan). Run
`python -m radix chain --estimate` first to see what a run would cost.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from typing import Any

from radix.simulation.chain import LearnerError, Words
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


# What a word of these languages can look like: letters, with hyphens between
# pieces. The generator only makes such words, and the metrics rely on it.
_WORD = re.compile(r"[a-z]+(-[a-z]+)*")


class ClaudeLearner:
    def __init__(self, model: str, effort: str = "medium", client: Any = None):
        if client is None:
            import anthropic  # only needed for real runs: pip install anthropic

            client = anthropic.Anthropic()
        self.model = model
        self.effort = effort
        self.client = client
        self.usage: list[tuple[int, int]] = []  # input and output tokens per call
        self.last_call: dict[str, Any] = {}  # what to save about the latest one

    def learn(self, seen: Words, asked: list[Meaning]) -> Words:
        options: dict[str, Any] = {}
        if self.model in _FALLBACK_MODELS:
            options = {
                "betas": ["server-side-fallback-2026-07-01"],
                "fallbacks": "default",
            }
        try:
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
        except _api_errors() as e:
            raise LearnerError(f"the call to {self.model} failed: {e}") from e
        # counted before anything is checked: a useless answer is billed too
        self.usage.append((response.usage.input_tokens, response.usage.output_tokens))
        self.last_call = {
            "answered_by": _answered_by(response),
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
        }
        text = _final_text(response.content)
        if response.stop_reason != "end_turn":
            raise LearnerError(
                f"{self.model} stopped early: {response.stop_reason}", text
            )
        return parse(text, asked)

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


def parse(text: str, asked: list[Meaning]) -> Words:
    """Read an answer, or raise LearnerError saying what is wrong with it.

    The schema makes the answer JSON of the right shape, but it can't say that
    each meaning comes exactly once or that a word is a word. Whatever got
    through here would be taught to the next learner as if it were language.
    """
    try:
        items = json.loads(text)["words"]
        said = [(item["meaning"].strip(), item["word"].strip()) for item in items]
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        raise LearnerError(f"not an answer: {e!r}", text) from e

    wanted = {m.describe(): m for m in asked}
    times = Counter(meaning for meaning, _ in said)
    problems = [f"no word for {m!r}" for m in wanted if m not in times]
    problems += [f"{m!r} answered {n} times" for m, n in times.items() if n > 1]
    problems += [f"{m!r} was not asked" for m in times if m not in wanted]
    problems += [
        f"{word!r} is not a word" for _, word in said if not _WORD.fullmatch(word)
    ]
    if problems:
        more = f"; and {len(problems) - 3} more" if len(problems) > 3 else ""
        raise LearnerError("; ".join(problems[:3]) + more, text)
    words = {wanted[meaning]: word for meaning, word in said}
    return {m: words[m] for m in asked}


def estimate(model: str, calls: int) -> float:
    """Rough dollars for `calls` generations, before anything is spent."""
    return calls * _price(model, *TOKENS_PER_CALL)


def _answered_by(response: Any) -> str:
    """The model whose words these are, which a refusal fallback can change."""
    for step in response.usage.iterations or []:
        if step.type == "fallback_message":
            return step.model
    return response.model


def _final_text(content: list[Any]) -> str:
    """The answer, without what a model wrote before it handed over to another."""
    text = ""
    for block in content:
        if block.type == "fallback":
            text = ""
        elif block.type == "text":
            text += block.text
    return text


def _api_errors() -> tuple[type[Exception], ...]:
    """What the API client raises, or nothing when it isn't installed."""
    try:
        import anthropic
    except ImportError:
        return ()
    return (anthropic.APIError,)


def _price(model: str, input_tokens: int, output_tokens: int) -> float:
    if model not in PRICES:
        raise ValueError(f"no price for {model}; known: {', '.join(PRICES)}")
    per_input, per_output = PRICES[model]
    return (input_tokens * per_input + output_tokens * per_output) / 1_000_000
