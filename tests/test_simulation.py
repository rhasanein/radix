"""Iterated learning: meanings, chains, learners and what they measure."""

from __future__ import annotations

import json
from itertools import pairwise
from pathlib import Path
from random import Random
from types import SimpleNamespace

import pytest

from radix.morphology import Cell
from radix.morphology.generator import generate_pair, make_stems
from radix.simulation.chain import LearnerError, run_chain
from radix.simulation.claude import ClaudeLearner, estimate, parse
from radix.simulation.learners import ExemplarLearner
from radix.simulation.meanings import VERBS, Meaning, all_meanings, speak
from radix.simulation.metrics import (
    _distance,
    compositionality,
    distinct_words,
    endings,
    summarize,
    topographic_similarity,
    transmission_error,
)
from radix.simulation.run import finished, read_records


def test_stems_are_distinct_and_three_letters():
    stems = make_stems(Random(1), 20)
    assert len(set(stems)) == 20
    assert all(len(stem) == 3 for stem in stems)


def test_a_meaning_reads_as_words():
    meaning = Meaning("walk", Cell("1", "pl", "past"))
    assert meaning.describe() == "walk, first person plural, past"


def test_generation_zero_has_a_word_for_every_meaning():
    a, _ = generate_pair(2)
    words = speak(a, seed=2)
    assert list(words) == all_meanings()
    assert len(words) == len(VERBS) * 12
    assert len(set(words.values())) == len(words)


def chain_of(language, learner, bottleneck=24, generations=3, seed=0):
    return run_chain(speak(language, seed), learner, generations, bottleneck, seed)


def test_a_chain_has_one_generation_per_learner_plus_the_start():
    a, _ = generate_pair(0)
    chain = chain_of(a, ExemplarLearner(), generations=5)
    assert [g.number for g in chain] == [0, 1, 2, 3, 4, 5]
    assert all(len(g.seen) == 24 for g in chain[1:])
    assert all(len(g.words) == 48 for g in chain)


def test_each_learner_is_taught_by_the_one_before():
    a, _ = generate_pair(0)
    chain = chain_of(a, ExemplarLearner())
    for before, after in pairwise(chain):
        assert all(before.words[m] == word for m, word in after.seen.items())


def test_the_same_seed_gives_the_same_chain():
    a, _ = generate_pair(0)
    assert chain_of(a, ExemplarLearner()) == chain_of(a, ExemplarLearner())


def test_without_a_bottleneck_nothing_changes():
    _, b = generate_pair(0)
    chain = chain_of(b, ExemplarLearner(), bottleneck=48)
    assert chain[-1].words == chain[0].words


def test_the_bottleneck_must_fit_the_language():
    a, _ = generate_pair(0)
    with pytest.raises(ValueError):
        chain_of(a, ExemplarLearner(), bottleneck=49)


def test_the_exemplar_learner_borrows_the_nearest_ending():
    walk = Meaning("walk", Cell("1", "sg", "present"))
    eat = Meaning("eat", Cell("2", "pl", "present"))
    seen = {walk: "dak-mi", eat: "pel-so-ka"}
    asked = [Meaning("walk", Cell("2", "pl", "past"))]
    # walk/1/sg/present shares the verb only; eat/2/pl/present shares person
    # and number, so its whole ending goes onto walk's stem
    assert ExemplarLearner().learn(seen, asked) == {asked[0]: "dak-so-ka"}


def test_an_agglutinative_start_is_fully_compositional():
    a, b = generate_pair(4)
    assert compositionality(speak(a, 4)) == 1.0
    assert compositionality(speak(b, 4)) == 0.0


def test_endings_counts_what_follows_the_stem():
    a, b = generate_pair(4)
    assert endings(speak(a, 4)) == 12
    assert endings(speak(b, 4)) == 12


def test_merged_words_lower_distinct_words():
    walk = Meaning("walk", Cell("1", "sg", "present"))
    eat = Meaning("eat", Cell("1", "sg", "present"))
    assert distinct_words({walk: "dak-mi", eat: "pel-mi"}) == 1.0
    assert distinct_words({walk: "dak-mi", eat: "dak-mi"}) == 0.5


@pytest.mark.parametrize(
    ("a", "b", "distance"),
    [
        ("dak", "dak", 0),
        ("dak-mi", "dak-mu", 1),
        ("dak", "", 3),
        ("kitten", "sitting", 3),
    ],
)
def test_edit_distance(a, b, distance):
    assert _distance(a, b) == distance


def test_a_summary_row_per_generation():
    _, b = generate_pair(0)
    rows = summarize(chain_of(b, ExemplarLearner(), generations=4))
    assert [row["generation"] for row in rows] == [0, 1, 2, 3, 4]
    assert "transmission_error" not in rows[0]
    assert all(0 <= row["unseen_accuracy"] <= 1 for row in rows[1:])


def test_a_collapsed_language_is_not_compositional():
    # One word for everything: its pieces turn up everywhere, but it says
    # nothing, so it scores zero.
    words = {m: "dak-mi" for m in all_meanings(("walk",))}
    assert compositionality(words) == 0.0


def test_the_baseline_wears_an_agglutinative_language_down():
    a, _ = generate_pair(0)
    rows = summarize(chain_of(a, ExemplarLearner(), generations=8))
    assert rows[0]["compositionality"] == 1.0
    assert rows[-1]["compositionality"] < 0.5
    assert rows[-1]["distinct_words"] < rows[0]["distinct_words"]


class FakeClaude:
    """Stands in for the API client: answers every meaning with `word`."""

    def __init__(self, word="dak-mi", stop_reason="end_turn"):
        self.word = word
        self.stop_reason = stop_reason
        self.requests = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **request):
        self.requests.append(request)
        asked = request["messages"][0]["content"].split("meanings:\n\n")[1].splitlines()
        answer = {"words": [{"meaning": m, "word": self.word} for m in asked]}
        return SimpleNamespace(
            model=request["model"],
            stop_reason=self.stop_reason,
            content=[SimpleNamespace(type="text", text=json.dumps(answer))],
            usage=SimpleNamespace(
                input_tokens=1_000, output_tokens=2_000, iterations=None
            ),
        )


def test_claude_is_taught_the_seen_words_and_asked_every_meaning():
    a, _ = generate_pair(0)
    fake = FakeClaude()
    learner = ClaudeLearner("claude-haiku-5-5", client=fake)
    chain = chain_of(a, learner, generations=2)
    assert len(fake.requests) == 2
    text = fake.requests[0]["messages"][0]["content"]
    assert all(f"{m.describe()}: {w}" in text for m, w in chain[1].seen.items())
    assert set(chain[1].words.values()) == {"dak-mi"}


def test_only_some_models_get_a_refusal_fallback():
    a, _ = generate_pair(0)
    cheap, dear = FakeClaude(), FakeClaude()
    chain_of(a, ClaudeLearner("claude-haiku-5-5", client=cheap), generations=1)
    chain_of(a, ClaudeLearner("claude-opus-5-5", client=dear), generations=1)
    assert "fallbacks" not in cheap.requests[0]
    assert dear.requests[0]["fallbacks"] == "default"


def test_a_call_says_which_model_answered():
    walk = Meaning("walk", Cell("1", "sg", "past"))
    fake = FakeClaude()
    learner = ClaudeLearner("claude-opus-5-5", client=fake)
    learner.learn({}, [walk])
    assert learner.last_call == {
        "answered_by": "claude-opus-5-5",
        "input_tokens": 1_000,
        "output_tokens": 2_000,
    }

    # The model declined partway and another one finished the job: the words
    # are the second model's, and the first one's half answer is dropped.
    def hand_over(**request):
        response = fake.create(**request)
        half = SimpleNamespace(type="text", text='{"words": [')
        response.content = [half, SimpleNamespace(type="fallback"), *response.content]
        response.usage.iterations = [
            SimpleNamespace(type="message", model="claude-opus-5-5"),
            SimpleNamespace(type="fallback_message", model="claude-sonnet-5-5"),
        ]
        return response

    fake.beta.messages.create = hand_over
    assert learner.learn({}, [walk]) == {walk: "dak-mi"}
    assert learner.last_call["answered_by"] == "claude-sonnet-5-5"


def test_a_refusal_stops_the_chain():
    a, _ = generate_pair(0)
    learner = ClaudeLearner(
        "claude-haiku-5-5", client=FakeClaude(stop_reason="refusal")
    )
    with pytest.raises(LearnerError, match="refusal"):
        chain_of(a, learner, generations=1)
    assert learner.cost > 0  # it was billed all the same


WALK = Meaning("walk", Cell("1", "sg", "past"))
EAT = Meaning("eat", Cell("1", "sg", "past"))


def answer(*pairs):
    return json.dumps({"words": [{"meaning": m, "word": w} for m, w in pairs]})


def test_a_good_answer_is_read_in_the_order_asked():
    text = answer((EAT.describe(), " pel-mi "), (WALK.describe(), "dak"))
    assert list(parse(text, [WALK, EAT]).items()) == [(WALK, "dak"), (EAT, "pel-mi")]


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        (answer((WALK.describe(), "dak")), "no word for 'eat, first"),
        (
            answer((WALK.describe(), "dak"), (EAT.describe(), "  ")),
            "'' is not a word",
        ),
        (
            answer((WALK.describe(), "dak"), (EAT.describe(), "I don't know")),
            "is not a word",
        ),
        (
            answer((WALK.describe(), "dak"), (EAT.describe(), "pel-")),
            "'pel-' is not a word",
        ),
        (
            answer(
                (WALK.describe(), "dak"),
                (EAT.describe(), "pel"),
                (WALK.describe(), "tor"),
            ),
            "'walk, first person singular, past' answered 2 times",
        ),
        (
            answer((WALK.describe(), "dak"), (EAT.describe(), "pel"), ("swim", "lum")),
            "'swim' was not asked",
        ),
        ("", "not an answer"),
        ('{"words": 3}', "not an answer"),
    ],
)
def test_a_bad_answer_is_refused_and_kept(text, problem):
    with pytest.raises(LearnerError, match=problem) as error:
        parse(text, [WALK, EAT])
    assert error.value.answer == text


def test_cost_is_counted_from_reported_tokens():
    a, _ = generate_pair(0)
    learner = ClaudeLearner("claude-haiku-5-5", client=FakeClaude())
    chain_of(a, learner, generations=3)
    # 3 calls of 1,000 tokens in at $0.10/M and 2,000 out at $0.50/M
    assert learner.cost == pytest.approx(3 * 0.0011)
    assert estimate("claude-haiku-5-5", 3) == pytest.approx(3 * 0.00112)


def test_topsim_is_high_for_parts_and_low_for_wholes():
    a, b = generate_pair(4)
    assert topographic_similarity(speak(a, 4)) > 0.7
    assert topographic_similarity(speak(b, 4)) < 0.6


def test_topsim_sees_structure_inside_a_syllable():
    # A fusional ending whose vowel marks tense, as Claude's chains drifted
    # to: compositionality can't see it, topsim can.
    vowel = {"present": "u", "past": "e"}
    consonant = dict(zip([(p, n) for p in "123" for n in ("sg", "pl")], "bmnspt"))
    words = {
        m: f"tor-{consonant[m.cell.person, m.cell.number]}{vowel[m.cell.tense]}"
        for m in all_meanings(("walk",))
    }
    arbitrary = speak(generate_pair(4)[1], 4)
    walk_only = {m: w for m, w in arbitrary.items() if m.verb == "walk"}
    assert compositionality(words) == 0.0
    assert topographic_similarity(words) > topographic_similarity(walk_only)


def test_dropping_hyphens_is_not_a_change():
    _, b = generate_pair(0)
    before = speak(b, 0)
    after = {m: w.replace("-", "") for m, w in before.items()}
    assert transmission_error(before, after) == 0.0


def test_a_hyphen_does_not_make_a_different_word():
    walk = Meaning("walk", Cell("1", "sg", "present"))
    eat = Meaning("eat", Cell("1", "sg", "present"))
    assert distinct_words({walk: "dak-mi", eat: "dakmi"}) == 0.5


def test_words_that_differ_only_by_a_hyphen_are_homonyms():
    a, _ = generate_pair(4)
    words = speak(a, 4)
    walk, eat = list(words)[1], list(words)[13]
    words[eat] = words[walk]
    same = compositionality(words)
    words[eat] = words[walk].replace("-", "", 1)
    assert compositionality(words) == same < 1.0


def test_the_saved_run_still_measures_the_same():
    # The numbers in experiments/iterated-learning/README.md: a change to a
    # metric that moves them has to be noticed.
    path = Path(__file__).parent.parent / "experiments" / "iterated-learning"
    records, _ = read_records(path / "2026-12-20-haiku-bottleneck12.jsonl")
    topsim = {
        start: [
            tuple(round(topographic_similarity(g.words), 2) for g in (c[0], c[10]))
            for (s, _), c in finished(records).items()
            if s == start
        ]
        for start in ("agglutinative", "intermediate", "fusional")
    }
    assert topsim == {
        "agglutinative": [(0.87, 0.86), (0.85, 0.86), (0.76, 0.78)],
        "intermediate": [(0.79, 0.77), (0.78, 0.73), (0.80, 0.82)],
        "fusional": [(0.44, 0.66), (0.50, 0.72), (0.47, 0.69)],
    }
    words = (g.words for chain in finished(records).values() for g in chain)
    for record, said in zip(records, words, strict=True):
        assert record["compositionality"] == round(compositionality(said), 3)
        assert record["distinct_words"] == round(distinct_words(said), 3)
