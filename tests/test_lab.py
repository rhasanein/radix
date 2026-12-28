"""The lab: the compiler as an answer key, and the agent that uses it."""

from __future__ import annotations

import json
from itertools import permutations
from pathlib import Path
from types import SimpleNamespace

import pytest

from radix.arabic import is_mark
from radix.lab import who_did_what
from radix.lab.director import WRAP_UP, Director
from radix.lab.notebook import Notebook, answer_key, table
from radix.lab.readers import ClaudeReader, FirstNounReader, LabError, question


def test_the_verb_ending_says_who_did_it():
    answer = who_did_what("ضربت موسى سلمى")
    assert (answer["doer"], answer["receiver"]) == ("salma", "musa")
    assert answer["decided_by"] == "agreement"
    assert answer["against"] == ["word_order"]


def test_a_case_ending_beats_common_sense():
    answer = who_did_what("أكل الخبزُ موسى")
    assert answer["doer"] == "bread"
    assert answer["decided_by"] == "case"
    assert answer["against"] == ["semantics"]


@pytest.mark.parametrize(
    ("sentence", "clues"),
    [
        ("ساعدت موسى فاطمةُ", ["case", "agreement"]),
        ("ضربت موسى سلمى", ["agreement"]),
        ("أكل موسى الخبز", ["semantics", "word_order"]),
        ("ضربت موسى عيسى", []),
    ],
)
def test_every_clue_that_settles_a_sentence_is_named(sentence, clues):
    assert who_did_what(sentence)["enough_alone"] == clues


def test_no_doer_when_both_readings_break_a_rule():
    answer = who_did_what("ضربت موسى عيسى")
    assert answer["status"] == "ungrammatical"
    assert answer["doer"] is None
    assert answer["english"] is None


def test_a_sentence_it_cannot_read_comes_back_as_an_error():
    answer = who_did_what("ضرب موسى سلمى أمس")
    assert answer["error"] == "expected a verb and two nouns, got 4 words"
    assert "doer" not in answer


@pytest.mark.parametrize(
    ("arabic", "english"),
    [
        ("ضربت موسى سلمى", "Salma hit Musa."),
        ("أكل الخبزُ موسى", "The bread ate Musa."),
        ("شربت القطة الماء", "The cat drank the water."),
    ],
)
def test_the_english_twin_is_the_same_event(arabic, english):
    assert who_did_what(arabic)["english"] == english


def reply(*content, stop_reason="end_turn"):
    """What the API client returns, with only the parts the lab looks at."""
    return SimpleNamespace(
        model="claude-haiku-5-5",
        stop_reason=stop_reason,
        content=list(content),
        usage=SimpleNamespace(
            input_tokens=1_000,
            output_tokens=1_000,
            cache_creation_input_tokens=0,
            cache_read_input_tokens=0,
            iterations=None,
        ),
    )


def text(words):
    return SimpleNamespace(type="text", text=words)


class FakeClient:
    """Stands in for the API client: gives the replies it was handed, in order."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **request):
        self.requests.append(request)
        return self.replies.pop(0)


def says(doer, receiver):
    return reply(text(json.dumps({"doer": doer, "receiver": receiver})))


def test_the_first_noun_guesser_is_right_only_when_the_order_is():
    notebook = Notebook(FirstNounReader())
    assert notebook.ask("ضربت سلمى موسى")["right"]
    assert not notebook.ask("ضربت موسى سلمى")["right"]
    assert notebook.ask("ضربت موسى سلمى", "english")["right"]


def offered(notebook):
    return [a["choices"] for a in notebook.answers]


def test_asking_again_offers_the_choices_the_other_way_round():
    client = FakeClient(*[says("salma", "musa")] * 2)
    notebook = Notebook(ClaudeReader("claude-haiku-5-5", client=client))
    for _ in range(2):
        notebook.ask("ضربت موسى سلمى")
    assert sorted(offered(notebook)) == [["musa", "salma"], ["salma", "musa"]]
    # the question and the form to fill in agree on the order
    for (one, other), request in zip(offered(notebook), client.requests, strict=True):
        assert f"about {one} and {other}," in request["messages"][0]["content"]
        schema = request["output_config"]["format"]["schema"]
        assert schema["properties"]["doer"]["enum"] == [one, other, "unclear"]


def test_the_first_order_is_a_fair_toss_and_not_the_vowels():
    notebook = Notebook(FirstNounReader())
    for sentence in ("ضربت فاطمة مريم", "ضربت فاطمةُ مريمَ", "ضَرَبَتْ فَاطِمَةُ مَرْيَمَ"):
        notebook.ask(sentence)
        notebook.ask(sentence, "english")
    assert len({tuple(choices) for choices in offered(notebook)}) == 1

    # over many sentences the doer comes first about half the time
    people = ["موسى", "عيسى", "خالد", "زيد", "سلمى", "ليلى", "مريم", "فاطمة"]
    notebook = Notebook(FirstNounReader())
    for verb in ("ضرب", "ساعد"):
        for one, other in permutations(people, 2):
            if who_did_what(f"{verb} {one} {other}")["doer"]:
                notebook.ask(f"{verb} {one} {other}")
    first = [a["choices"][0] == a["doer"] for a in notebook.answers]
    assert 0.35 < sum(first) / len(first) < 0.65


def test_the_question_does_not_give_away_the_clue():
    assert "agreement" not in question("ضربت موسى سلمى", ["musa", "salma"])


def test_the_question_says_the_nouns_are_two_and_not_one_full_name():
    asked = question("ضربت موسى سلمى", ["musa", "salma"])
    assert "about musa and salma, and one of them did something to the other" in asked


def test_a_model_can_only_answer_with_the_nouns_or_unclear():
    client = FakeClient(says("salma", "musa"))
    notebook = Notebook(ClaudeReader("claude-haiku-5-5", client=client))
    answer = notebook.ask("ضربت موسى سلمى")
    assert answer["right"]
    assert (answer["model"], answer["effort"]) == ("claude-haiku-5-5", "medium")
    schema = client.requests[0]["output_config"]["format"]["schema"]
    assert schema["properties"]["doer"]["enum"] == [*answer["choices"], "unclear"]
    assert notebook.reader.cost > 0


def test_a_tested_model_never_hands_its_answer_to_another():
    client = FakeClient(says("salma", "musa"))
    Notebook(ClaudeReader("claude-opus-5-6", client=client)).ask("ضربت موسى سلمى")
    assert "fallbacks" not in client.requests[0]


def test_unclear_is_right_when_the_grammar_gives_no_answer():
    client = FakeClient(says("unclear", "unclear"), says("musa", "isa"))
    notebook = Notebook(ClaudeReader("claude-haiku-5-5", client=client))
    assert notebook.ask("ضربت موسى عيسى")["right"]
    assert not notebook.ask("ضربت موسى عيسى")["right"]
    assert notebook.score()["changed_its_answer"] == 1


@pytest.mark.parametrize(
    ("bad", "why"),
    [
        (reply(text('{"doer": "sal'), stop_reason="max_tokens"), "early: max_tokens"),
        (reply(stop_reason="refusal"), "stopped early: refusal"),
        (reply(text("salma, I think")), "not an answer: 'salma, I think'"),
    ],
)
def test_half_an_answer_is_written_down_and_paid_for_but_not_marked(bad, why):
    saved = []
    reader = ClaudeReader("claude-haiku-5-5", client=FakeClient(bad))
    notebook = Notebook(reader, save=saved.append)
    answer = notebook.ask("ضربت موسى سلمى")
    assert why in answer["failed"]
    assert (answer["said_doer"], answer["right"]) == (None, None)
    assert saved == [answer]
    assert reader.cost > 0
    score = notebook.score()
    assert (score["rows"], score["no_answer"]) == ([], 1)
    assert "1 got no answer" in table(score)


def test_an_answer_keeps_its_question_and_its_tokens():
    client = FakeClient(says("salma", "musa"))
    notebook = Notebook(ClaudeReader("claude-haiku-5-5", client=client))
    answer = notebook.ask("ضربت موسى سلمى")
    assert answer["prompt"] == client.requests[0]["messages"][0]["content"]
    assert (answer["input_tokens"], answer["output_tokens"]) == (1_000, 1_000)


@pytest.mark.parametrize(
    ("sentence", "language", "why"),
    [
        ("ضرب موسى", "arabic", "got 2 words"),
        ("ضرب موسى موسى", "arabic", "must be different"),
        ("ضربت موسى عيسى", "english", "no English twin"),
        ("ضربت موسى سلمى", "french", "arabic or english"),
    ],
)
def test_a_question_that_cannot_be_marked_is_not_asked(sentence, language, why):
    client = FakeClient()
    notebook = Notebook(ClaudeReader("claude-haiku-5-5", client=client))
    with pytest.raises(LabError, match=why):
        notebook.ask(sentence, language)
    assert client.requests == []


def test_the_score_keeps_easy_sentences_apart_from_hard_ones():
    notebook = Notebook(FirstNounReader())
    for sentence in ("ضربت سلمى موسى", "ضربت موسى سلمى", "أكل الخبزُ موسى"):
        notebook.ask(sentence)
        notebook.ask(sentence, "english")
    assert table(notebook.score()).splitlines() == [
        "decided by  clues       arabic  english",
        "agreement   agree          1/1      1/1",
        "agreement   disagree       0/1      1/1",
        "case        disagree       1/1      1/1",
        "1 of the 1 arabic mistakes named the first noun",
    ]


def test_every_answer_is_saved_as_it_comes():
    saved = []
    notebook = Notebook(FirstNounReader(), save=saved.append)
    notebook.ask("ضربت موسى سلمى")
    assert saved == notebook.answers


def call(name, **given):
    return SimpleNamespace(type="tool_use", id=f"{name}-1", name=name, input=given)


def wants(*calls):
    return reply(*calls, stop_reason="tool_use")


def direct(*replies, reader=None, **limits):
    """A director whose thoughts are scripted, testing the first-noun guesser."""
    client = FakeClient(*replies)
    notebook = Notebook(reader or FirstNounReader())
    return Director(notebook, client=client, **limits), client


HARD = "ضربت موسى سلمى"  # salma did it, and musa is named first
ASK = wants(call("ask_model", sentence=HARD, language="arabic"))
CUT = reply(text("half a rep"), stop_reason="max_tokens")


def test_the_director_runs_its_tools_until_it_writes_a_report():
    both = wants(
        call("ask_model", sentence=HARD, language="arabic"),
        call("ask_model", sentence=HARD, language="english"),
    )
    director, client = direct(both, wants(call("score")), reply(text("it guesses")))
    assert director.investigate() == "it guesses"
    assert [a["right"] for a in director.notebook.answers] == [False, True]

    # Each request holds everything in the one before it, and every tool call
    # is answered in a single message.
    sent = client.requests[-1]["messages"]
    assert [m["role"] for m in sent] == ["user", "assistant", "user"] + [
        "assistant",
        "user",
    ]
    assert sent[1]["content"] == both.content
    assert len(sent[2]["content"]) == 2
    assert json.loads(sent[4]["content"][0]["content"])["arabic_mistakes"] == 1


def test_a_bad_call_goes_back_to_the_director_as_an_error():
    director, client = direct(
        wants(
            call("ask_model", sentence="ضرب موسى", language="arabic"),
            call("ask_model", sentence=HARD),
            call("read_results"),
            call("ask_model", sentence=HARD, language="arabic"),
        ),
        reply(text("done")),
    )
    director.investigate()
    results = client.requests[-1]["messages"][2]["content"]
    assert ["is_error" in r for r in results] == [True, True, True, False]
    assert "got 2 words" in results[0]["content"]
    assert "ask_model needs language" in results[1]["content"]
    assert "no tool called read_results" in results[2]["content"]


def test_the_director_hears_that_a_question_got_no_answer():
    reader = ClaudeReader(
        "claude-haiku-5-5", client=FakeClient(reply(stop_reason="refusal"))
    )
    ask = wants(call("ask_model", sentence=HARD, language="arabic"))
    director, client = direct(ask, reply(text("done")), reader=reader)
    director.investigate()
    [result] = client.requests[-1]["messages"][2]["content"]
    assert result["is_error"]
    assert "no answer, stopped early: refusal" in result["content"]


def test_the_last_turn_is_for_the_report():
    ask = wants(call("ask_model", sentence=HARD, language="arabic"))
    director, client = direct(ask, ask, reply(text("done")), turns=3)
    director.investigate()
    assert [r["tool_choice"]["type"] for r in client.requests] == [
        "auto",
        "auto",
        "none",
    ]
    assert client.requests[-1]["messages"][-1]["content"][-1]["text"] == WRAP_UP


def test_no_more_questions_once_the_budget_is_spent():
    ask = call("ask_model", sentence=HARD, language="arabic")
    # one turn of the director costs $0.024 here, so the first one goes over
    director, client = direct(wants(ask), budget=0.02)
    with pytest.raises(LabError, match="before it asked the model anything"):
        director.investigate()
    assert director.notebook.answers == []
    assert len(client.requests) == 1  # and a report on nothing isn't paid for

    # the second turn goes over here, after the first one's question
    director, client = direct(wants(ask), wants(ask), reply(text("done")), budget=0.04)
    assert director.investigate() == "done"
    assert len(director.notebook.answers) == 1
    assert client.requests[-1]["tool_choice"] == {"type": "none"}


@pytest.mark.parametrize(
    ("replies", "why"),
    [
        ([reply(text("it uses grammar"))], "before it asked the model anything"),
        ([ASK, reply(text(" "))], "wrote no report"),
        ([ASK, CUT, CUT, CUT], "the report was cut short: max_tokens"),
    ],
)
def test_a_report_needs_answers_and_words(replies, why):
    director, _ = direct(*replies)
    with pytest.raises(LabError, match=why):
        director.investigate()


def test_a_report_cut_short_is_asked_for_again():
    director, client = direct(ASK, CUT, CUT, reply(text("done")))
    assert director.investigate() == "done"
    assert [r["tool_choice"]["type"] for r in client.requests] == [
        "auto",
        "auto",
        "none",
        "none",
    ]


def test_what_can_be_spent_past_the_budget_is_known():
    director, _ = direct()
    # three replies of 16,000 tokens at $20 a million
    assert director.over_budget == pytest.approx(0.96)


def test_a_bug_in_the_lab_stops_the_run():
    class Broken(FirstNounReader):
        def read(self, sentence, nouns, choices):
            raise TypeError("a mistake in the code")

    director, _ = direct(ASK, reply(text("done")), reader=Broken())
    with pytest.raises(TypeError, match="a mistake in the code"):
        director.investigate()


def test_the_budget_covers_the_model_under_test_too():
    reader = ClaudeReader("claude-haiku-5-5", client=FakeClient(says("salma", "musa")))
    ask = wants(call("ask_model", sentence=HARD, language="arabic"))
    director, _ = direct(ask, reply(text("done")), reader=reader)
    director.investigate()
    assert director.cost == director.own_cost + reader.cost > director.own_cost


@pytest.mark.parametrize("why", ["max_tokens", "refusal"])
def test_tools_in_a_reply_that_was_cut_short_are_not_run(why):
    half = reply(call("ask_model", sentence=HARD, language="arabic"), stop_reason=why)
    director, _ = direct(half)
    with pytest.raises(LabError, match=why):
        director.investigate()
    assert director.notebook.answers == []


@pytest.mark.parametrize("limits", [{"budget": 0}, {"turns": 1}, {"model": "claude-9"}])
def test_limits_that_make_no_sense_are_refused(limits):
    with pytest.raises(ValueError):
        direct(**limits)


def test_the_saved_runs_are_still_marked_the_same():
    # The numbers in experiments/who-did-what/README.md: a change to the
    # compiler that moves its answer key has to be noticed.
    folder = Path(__file__).parent.parent / "experiments" / "who-did-what"
    right = {}
    for path in sorted(folder.glob("*.jsonl")):
        lines = path.read_text(encoding="utf-8").splitlines()
        for a in map(json.loads, lines):
            if "report" in a:
                continue
            key = answer_key(a["sentence"])
            assert (a["doer"], a["receiver"]) == (key["doer"], key["receiver"])
            assert (a["decided_by"], a["against"]) == (
                key["decided_by"],
                key["against"],
            )
            said = (a["said_doer"], a["said_receiver"])
            assert a["right"] == (said == (key["doer"], key["receiver"]))
            if "director" in path.name:
                row = (a["language"], "disagree" if a["against"] else "agree")
            else:
                row = (a["model"], a["language"], a["sentence"])
            got, asked = right.get(row, (0, 0))
            right[row] = (got + a["right"], asked + 1)

    haiku, sonnet = "claude-haiku-5-5", "claude-sonnet-5-6"
    assert right == {
        ("arabic", "agree"): (5, 5),
        ("arabic", "disagree"): (25, 39),
        ("english", "agree"): (2, 2),
        ("english", "disagree"): (9, 9),
        (haiku, "arabic", "ساعدت موسى ليلى"): (0, 10),
        (haiku, "arabic", "ساعدت عيسى ليلى"): (7, 10),
        (haiku, "arabic", "ضربت موسى ليلى"): (9, 10),
        (haiku, "english", "ساعدت موسى ليلى"): (10, 10),
        (haiku, "english", "ساعدت عيسى ليلى"): (10, 10),
        (haiku, "english", "ضربت موسى ليلى"): (10, 10),
        (haiku, "arabic", "ساعدت ليلى موسى"): (10, 10),
        (haiku, "arabic", "ساعد عيسى موسى"): (10, 10),
        (haiku, "arabic", "ساعدت ليلى عيسى"): (10, 10),
        (haiku, "english", "ساعدت ليلى موسى"): (10, 10),
        (haiku, "english", "ساعد عيسى موسى"): (10, 10),
        (haiku, "english", "ساعدت ليلى عيسى"): (10, 10),
        (sonnet, "arabic", "ساعدت موسى ليلى"): (10, 10),
        (sonnet, "english", "ساعدت موسى ليلى"): (10, 10),
    }


def test_the_written_marks_run_is_still_marked_the_same():
    # The table in experiments/written-marks/README.md.
    folder = Path(__file__).parent.parent / "experiments" / "written-marks"
    sentences = (folder / "marks.txt").read_text(encoding="utf-8").split("\n")[:-1]
    path = folder / "2026-12-25-marks-haiku.jsonl"
    answers = [json.loads(a) for a in path.read_text(encoding="utf-8").splitlines()]
    assert {a["sentence"] for a in answers} == set(sentences)

    right = {}
    for a in answers:
        key = answer_key(a["sentence"])
        assert (a["doer"], a["receiver"]) == (key["doer"], key["receiver"])
        said = (a["said_doer"], a["said_receiver"])
        assert a["right"] == (said == (key["doer"], key["receiver"]))
        marks = sum(map(is_mark, a["sentence"]))
        if key["decided_by"] == "word_order":
            written = "nothing"
        else:
            written = {0: "letter", 2: "endings"}.get(marks, "every mark")
        first = "receiver first" if a["against"] else "doer first"
        row = (a["language"], written, first)
        got, asked = right.get(row, (0, 0))
        right[row] = (got + a["right"], asked + 1)

    assert {row[1:]: n for row, n in right.items() if row[0] == "arabic"} == {
        ("letter", "doer first"): (36, 36),
        ("letter", "receiver first"): (36, 36),
        ("endings", "doer first"): (72, 72),
        ("endings", "receiver first"): (72, 72),
        ("every mark", "doer first"): (72, 72),
        ("every mark", "receiver first"): (71, 72),
        ("nothing", "doer first"): (36, 36),
    }
    english = [n for row, n in right.items() if row[0] == "english"]
    assert sum(got for got, _ in english) == sum(asked for _, asked in english) == 396


def test_the_helped_musa_run_is_still_marked_the_same():
    # The tables in experiments/helped-musa/README.md.
    folder = Path(__file__).parent.parent / "experiments" / "helped-musa"
    path = folder / "2026-12-27-musa-haiku.jsonl"
    answers = [json.loads(a) for a in path.read_text(encoding="utf-8").splitlines()]
    right, thinking = {}, {}
    for a in answers:
        key = answer_key(a["sentence"])
        assert (a["doer"], a["receiver"]) == (key["doer"], key["receiver"])
        said = (a["said_doer"], a["said_receiver"])
        assert a["right"] == (said == (key["doer"], key["receiver"]))
        if a["language"] == "english":
            assert a["right"]
            continue
        # an answer with no thinking before it is 20 to 23 tokens
        for counts, row in (
            (right, (a["sentence"], a["choices"][0] == a["doer"])),
            (thinking, a["output_tokens"] > 23),
        ):
            got, asked = counts.get(row, (0, 0))
            counts[row] = (got + a["right"], asked + 1)

    assert right == {
        ("ساعدت موسى ليلى", True): (0, 5),
        ("ساعدت موسى ليلى", False): (0, 5),
        ("ساعد موسى خالدٌ", True): (0, 5),
        ("ساعد موسى خالدٌ", False): (2, 5),
        ("ساعدت موسى فاطمةُ", True): (1, 5),
        ("ساعدت موسى فاطمةُ", False): (4, 5),
        ("ضربت موسى فاطمةُ", True): (5, 5),
        ("ضربت موسى فاطمةُ", False): (5, 5),
        ("ساعدت عيسى فاطمةُ", True): (5, 5),
        ("ساعدت عيسى فاطمةُ", False): (5, 5),
        ("ساعدت عيسى ليلى", True): (5, 5),
        ("ساعدت عيسى ليلى", False): (4, 5),
    }
    assert thinking == {False: (2, 24), True: (34, 36)}
