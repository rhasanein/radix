"""The director: an agent that runs the lab's experiments.

`ask` puts a fixed list of sentences to a model. The director is given a
question instead, and decides for itself which sentence to try next, from
what the last answers showed.

An agent is a loop. Send Claude the conversation and a list of tools. If it
asks for a tool, run it, add the result to the conversation, and send it all
again. If it doesn't, what it wrote is the report. Everything else here is
about stopping: after so many turns, once the budget is spent, or when a
reply is cut short.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from radix.claude import (
    api_errors,
    check_model,
    fallback_options,
    final_text,
    new_client,
    price,
    price_of,
)
from radix.lab.notebook import LANGUAGES, Notebook
from radix.lab.readers import LabError
from radix.lab.tools import who_did_what
from radix.syntax.lexicon import default_lexicon

QUESTION = (
    "Does this model use Arabic grammar to tell who did what, or does it guess"
    " from word order and common sense?"
)

SYSTEM = """\
You are the director of Radix, a lab that studies how grammar carries meaning. \
You are testing one AI model on short sentences: can it tell who did what to \
whom? A compiler works out the right answer by rule, and four clues can decide \
it: case (a noun's ending), agreement (the verb's ending matches the doer's \
gender), semantics (bread can't eat), and word_order (the doer usually comes \
first).

How to work:
- Say what you expect before you test it.
- Begin with a few easy sentences, where `against` is empty. If the model \
misses those, its mistakes on harder ones say nothing about grammar.
- Then try sentences where `against` names a clue that points the wrong way.
- Change one thing at a time, so that a different answer has one cause.
- Ask the English version too. It is the same event, told by word order alone, \
so it shows whether the Arabic was the hard part.
- When the model gets one wrong, ask it again, then try sentences close to it. \
One mistake can be luck.
- Ask for several tools in the same turn when they don't depend on each other.

Then write the report, in plain words and under 250 of them. Answer the \
question first. Quote the sentences that show it. Take every number from \
`score`. "I found no difference" is a good answer if that is what you found. \
Say what the test can't show: it is one model, and you chose the sentences as \
you went, so the score is not a fair measure of how often it is right.

Sentences are Arabic: one past-tense verb and two different nouns, in any \
order, from the words below and no others. The verb takes a final ت when the \
doer is feminine. Case shows as a vowel on the last letter, ُ for the doer and \
َ for the receiver, or on خالد and زيد as خالدٌ and خالدًا. موسى, عيسى, سلمى \
and ليلى never show it.

"""

# The longest one reply can be, thinking included.
MAX_TOKENS = 16_000
REPORT_TRIES = 2

WRAP_UP = "There is no more testing after this. Write the report from what you have."

_SENTENCE = {"type": "string", "description": "an Arabic sentence, e.g. ضربت موسى سلمى"}


def _tool(name: str, description: str, **properties: dict) -> dict:
    return {
        "name": name,
        "description": description,
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": properties,
            "required": list(properties),
            "additionalProperties": False,
        },
    }


TOOLS = [
    _tool(
        "who_did_what",
        "The compiler's answer for a sentence: who did it, to whom, the clue that "
        "decided, any clues against, and every clue that is enough alone. Free. "
        "Use it to check a sentence tests what you mean it to before you ask the "
        "model.",
        sentence=_SENTENCE,
    ),
    _tool(
        "ask_model",
        "Ask the model under test who did what, and mark its answer. It sees only "
        "the sentence, never the clues or earlier questions. Asking the same "
        "sentence again gets a fresh answer. Costs money. For english, still give "
        "the Arabic sentence: it is translated for you.",
        sentence=_SENTENCE,
        language={"type": "string", "enum": list(LANGUAGES)},
    ),
    _tool(
        "score",
        "How many answers were right so far, by the clue that decided and by "
        "language. Free. The report's numbers come from here.",
    ),
]


# The part of an answer the director needs. It is sent again on every later turn,
# so the rest stays in the notebook.
_SHOWN = (
    "asked",
    "said_doer",
    "said_receiver",
    "doer",
    "receiver",
    "right",
    "decided_by",
    "against",
)


class Director:
    """Runs one investigation. What it asked and heard is in `notebook`."""

    def __init__(
        self,
        notebook: Notebook,
        model: str = "claude-opus-5-6",
        effort: str = "medium",
        budget: float = 0.50,
        turns: int = 15,
        client: Any = None,
        progress: Callable[[str], None] = lambda text: None,
    ):
        check_model(model)
        if budget <= 0:
            raise ValueError(f"the budget must be more than 0, got {budget}")
        if turns < 2:
            raise ValueError(f"the director needs at least 2 turns, got {turns}")
        self.notebook = notebook
        self.model = model
        self.effort = effort
        self.budget = budget
        self.turns = turns
        self.client = client or new_client()
        self.progress = progress
        self.own_cost = 0.0

    @property
    def cost(self) -> float:
        """Dollars so far: the director's thinking and the answers it paid for."""
        return self.own_cost + self.notebook.reader.cost

    @property
    def out_of_money(self) -> bool:
        return self.cost >= self.budget

    @property
    def over_budget(self) -> float:
        """Dollars the replies can add once the budget is spent, at the most.

        That is the turn that spends the last of it, and then the report. What
        they read costs a few cents more.
        """
        return (1 + REPORT_TRIES) * price(self.model, 0, MAX_TOKENS)

    def investigate(self, question: str = QUESTION) -> str:
        """Work on a question until there is a report, and return the report."""
        start = (
            f"{question}\n\nThe model you are testing is {self.notebook.reader.name}."
        )
        messages: list[dict] = [
            {"role": "user", "content": [{"type": "text", "text": start}]}
        ]
        for _ in range(self.turns - 1):  # the last turn is for the report
            if self.out_of_money:
                break
            response = self._think(messages, may_use_tools=True)
            if response.stop_reason == "end_turn":
                return self._checked(final_text(response.content))
            # A reply cut short can end in half a tool call that looks whole,
            # so tools run only when the API says the reply is a tool call.
            if response.stop_reason != "tool_use":
                if not self.notebook.answers:
                    raise LabError(
                        f"the director stopped early: {response.stop_reason}"
                    )
                break  # what it heard is paid for, so ask for the report
            calls = [block for block in response.content if block.type == "tool_use"]
            # The conversation only ever grows. Claude's own turn goes back
            # whole, thinking included, and every call gets one result.
            messages.append({"role": "assistant", "content": response.content})
            messages.append(
                {"role": "user", "content": [self._answer(call) for call in calls]}
            )
        return self._report(messages)

    def _report(self, messages: list[dict]) -> str:
        """Ask for the report, and once more if it was cut short."""
        self._need_answers()
        messages[-1]["content"].append({"type": "text", "text": WRAP_UP})
        for _ in range(REPORT_TRIES):
            response = self._think(messages, may_use_tools=False)
            if response.stop_reason == "end_turn":
                return self._checked(final_text(response.content))
        raise LabError(f"the report was cut short: {response.stop_reason}")

    def _checked(self, report: str) -> str:
        """A report has to say something, and to have something to go on."""
        self._need_answers()
        if not report.strip():
            raise LabError("the director wrote no report")
        return report.strip()

    def _need_answers(self) -> None:
        if not self.notebook.answers:
            raise LabError("the director stopped before it asked the model anything")

    def _think(self, messages: list[dict], may_use_tools: bool) -> Any:
        """One turn: the whole conversation goes out, one reply comes back."""
        try:
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=MAX_TOKENS,
                system=SYSTEM + vocabulary(),
                tools=TOOLS,
                tool_choice={"type": "auto" if may_use_tools else "none"},
                messages=messages,
                output_config={"effort": self.effort},
                # every turn sends the last one again, and cached input is cheap
                cache_control={"type": "ephemeral"},
                **fallback_options(self.model),
            )
        except api_errors() as e:
            raise LabError(f"the call to {self.model} failed: {e}") from e
        self.own_cost += price_of(self.model, response.usage)
        return response

    def _answer(self, call: Any) -> dict:
        """Run one tool. A failure is a result too: the director can read it.

        Only what the lab refused goes back. A mistake in the lab's own code
        stops the run, or the director would report on it as if it were news.
        """
        result = {"type": "tool_result", "tool_use_id": call.id}
        try:
            found = self._run(call.name, call.input)
        except LabError as e:
            self.progress(f"{call.name}: {e}")
            return {**result, "content": f"error: {e}", "is_error": True}
        return {**result, "content": json.dumps(found, ensure_ascii=False)}

    def _run(self, name: str, given: dict) -> dict:
        needed = {tool["name"]: tool["input_schema"]["required"] for tool in TOOLS}
        if name not in needed:
            raise LabError(f"there is no tool called {name}")
        if missing := [field for field in needed[name] if field not in given]:
            raise LabError(f"{name} needs {' and '.join(missing)}")
        if name == "who_did_what":
            return who_did_what(given["sentence"])
        if name == "score":
            return self.notebook.score()
        if self.out_of_money:
            raise LabError("the budget is spent, so no more questions")
        answer = self.notebook.ask(given["sentence"], given["language"])
        if answer["failed"]:
            raise LabError(f"no answer, {answer['failed']}")
        mark = "right" if answer["right"] else "wrong"
        self.progress(f"{answer['asked']}  {answer['said_doer']}: {mark}")
        return {field: answer[field] for field in _SHOWN}


def vocabulary() -> str:
    """Every word the compiler knows, for the director's instructions."""
    lexicon = default_lexicon()
    nouns = [
        f"{n.word} {n.gloss} ({n.gender.value} {n.category})" for n in lexicon.nouns
    ]
    verbs = [
        f"{v.word} {v.gloss} (by {'/'.join(sorted(v.subjects))},"
        f" to {'/'.join(sorted(v.objects))})"
        for v in lexicon.verbs
    ]
    return "Verbs:\n" + "\n".join(verbs) + "\n\nNouns:\n" + "\n".join(nouns)
