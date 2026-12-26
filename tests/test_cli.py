"""The command line: what `python -m radix` prints, and how it fails."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from radix.__main__ import main
from radix.lab.readers import Answer, FirstNounReader, LabError
from radix.simulation.chain import LearnerError
from radix.simulation.learners import ExemplarLearner
from radix.simulation.run import code_version


def test_compile_prints_both_stages(capsys):
    assert main(["compile", "ضربت موسى سلمى"]) == 0
    assert capsys.readouterr().out == (
        "(hit :agent salma :patient musa)\nhit({agent: salma, patient: musa});\n"
    )


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_run_prints_what_happened(capsys):
    assert main(["run", "ضربت موسى سلمى"]) == 0
    assert capsys.readouterr().out == "salma hit musa\n"


def test_run_refuses_a_sentence_without_a_winner(capsys):
    assert main(["run", "ضربت موسى عيسى"]) == 1
    assert "ungrammatical" in capsys.readouterr().err


def test_parse_explains_the_outcome_and_every_verdict(capsys):
    assert main(["parse", "أكل الخبز موسى"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[1] == "preferred by semantics: موسى is the subject, الخبز the object"
    # Two readings, each with a header and four verdicts.
    assert sum("subject" in line and "object" in line for line in out[3:]) == 2
    assert sum(line.startswith("    ") for line in out) == 8


def test_parse_without_a_mechanism(capsys):
    assert main(["parse", "أكل الخبز موسى", "--without", "semantics"]) == 0
    out = capsys.readouterr().out
    assert "preferred by word_order: الخبز is the subject" in out
    assert "semantics" not in out


def test_parse_as_json(capsys):
    assert main(["parse", "ضربت موسى سلمى", "--json"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "resolved"
    assert result["readings"][result["best"]]["subject"]["gloss"] == "salma"


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (["parse", "ضربت موسى"], "got 2 words"),
        (["parse", "طبخ موسى سلمى"], "unknown word: طبخ"),
        (["compile", "ضربت موسى عيسى"], "ungrammatical"),
    ],
)
def test_errors_go_to_stderr(capsys, argv, message):
    assert main(argv) == 1
    assert message in capsys.readouterr().err


def test_a_command_is_required():
    with pytest.raises(SystemExit):
        main([])


def test_chain_prints_a_row_per_generation(capsys):
    assert main(["chain", "--start", "fusional", "--generations", "3"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1 + 4  # header, then generations 0 to 3
    assert "compositionality" in lines[0]


def test_chain_saves_every_word(tmp_path, capsys):
    out = tmp_path / "chains.jsonl"
    assert main(["chain", "--generations", "2", "--out", str(out)]) == 0
    records = [json.loads(line) for line in out.read_text().splitlines()]
    assert len(records) == 3 * 3  # three starts, generations 0 to 2
    assert len(records[0]["words"]) == 48
    assert records[1]["seen"] and not records[0]["seen"]


def test_claude_chain_estimates_before_spending(capsys):
    argv = ["chain", "--learner", "claude", "--model", "claude-haiku-5-5"]
    assert main([*argv, "--chains", "5", "--estimate"]) == 0
    assert capsys.readouterr().err == "150 calls to claude-haiku-5-5, about $0.17\n"


def test_claude_chain_needs_a_model(capsys):
    assert main(["chain", "--learner", "claude"]) == 1
    assert "--model" in capsys.readouterr().err


def test_chain_reports_each_generation_as_it_goes(capsys):
    assert main(["chain", "--start", "fusional", "--generations", "2"]) == 0
    assert capsys.readouterr().err.splitlines() == [
        "fusional chain 0: generation 1 of 2",
        "fusional chain 0: generation 2 of 2",
    ]


def test_each_saved_line_says_how_it_was_made(tmp_path, capsys):
    out = tmp_path / "chains.jsonl"
    assert (
        main(["chain", "--generations", "1", "--bottleneck", "12", "--out", str(out)])
        == 0
    )
    record = json.loads(out.read_text().splitlines()[0])
    assert record["learner"] == "exemplar"
    assert record["bottleneck"] == 12
    assert record["model"] is None
    assert record["code"] == code_version()


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (["--bottleneck", "49"], "bottleneck must be 1 to 48, got 49"),
        (["--bottleneck", "0"], "bottleneck must be 1 to 48, got 0"),
        (["--chains", "-1"], "chains must be at least 1, got -1"),
        (["--generations", "0"], "generations must be at least 1, got 0"),
        (["--learner", "claude", "--model", "claude-2"], "no price for claude-2"),
    ],
)
def test_a_bad_setting_is_refused_before_the_file_is_made(
    tmp_path, capsys, argv, message
):
    out = tmp_path / "chains.jsonl"
    assert main(["chain", *argv, "--out", str(out)]) == 1
    assert message in capsys.readouterr().err
    assert not out.exists()


def test_an_existing_file_is_never_written_over(tmp_path, capsys):
    out = tmp_path / "chains.jsonl"
    out.write_text("a run that cost money\n")
    assert main(["chain", "--out", str(out)]) == 1
    assert "already exists" in capsys.readouterr().err
    assert out.read_text() == "a run that cost money\n"


class FailsAfter:
    """An exemplar learner that breaks after `calls` answers, as an API can."""

    def __init__(self, calls):
        self.calls = calls

    def learn(self, seen, asked):
        if self.calls == 0:
            raise RuntimeError("the connection dropped")
        self.calls -= 1
        return ExemplarLearner().learn(seen, asked)


def test_a_learner_that_fails_costs_nothing_that_came_before(tmp_path, monkeypatch):
    monkeypatch.setattr("radix.__main__.ExemplarLearner", lambda: FailsAfter(2))
    out = tmp_path / "chains.jsonl"
    with pytest.raises(RuntimeError, match="dropped"):
        main(["chain", "--start", "fusional", "--out", str(out)])
    saved = [json.loads(line) for line in out.read_text().splitlines()]
    assert [record["generation"] for record in saved] == [0, 1, 2]


def chain_to(out, *more):
    return main(["chain", "--generations", "4", "--out", str(out), *more])


@pytest.mark.parametrize("calls", [0, 2, 6])
def test_a_resumed_run_ends_up_the_same_as_an_unbroken_one(
    tmp_path, monkeypatch, capsys, calls
):
    whole, broken = tmp_path / "whole.jsonl", tmp_path / "broken.jsonl"
    assert chain_to(whole) == 0
    unbroken_table = capsys.readouterr().out
    with monkeypatch.context() as patch:
        patch.setattr("radix.__main__.ExemplarLearner", lambda: FailsAfter(calls))
        with pytest.raises(RuntimeError):
            chain_to(broken)
    assert "--resume" in capsys.readouterr().err
    # as if it had also been killed in the middle of writing a line
    with broken.open("a") as f:
        f.write('{"learner": "exem')
    assert chain_to(broken, "--resume") == 0
    assert broken.read_bytes() == whole.read_bytes()
    assert capsys.readouterr().out == unbroken_table


def test_a_finished_run_can_be_made_longer(tmp_path):
    short, long = tmp_path / "short.jsonl", tmp_path / "long.jsonl"
    main(["chain", "--start", "fusional", "--generations", "2", "--out", str(short)])
    argv = ["chain", "--start", "fusional", "--generations", "5", "--out"]
    assert main([*argv, str(short), "--resume"]) == 0
    assert main([*argv, str(long)]) == 0
    assert short.read_bytes() == long.read_bytes()


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (["--bottleneck", "12"], "made with bottleneck 24, not 12"),
        (["--seed", "7"], "made with seed 0, not 7"),
        (["--learner", "claude", "--model", "claude-haiku-5-5"], "learner exemplar"),
    ],
)
def test_resuming_with_other_settings_is_refused(tmp_path, capsys, argv, message):
    out = tmp_path / "chains.jsonl"
    chain_to(out)
    before = out.read_bytes()
    assert chain_to(out, "--resume", *argv) == 1
    assert message in capsys.readouterr().err
    assert out.read_bytes() == before


def test_resuming_needs_a_run(tmp_path, capsys):
    assert main(["chain", "--resume"]) == 1
    assert "--resume needs --out" in capsys.readouterr().err
    notes = tmp_path / "notes.txt"
    notes.write_text("not a run")
    assert chain_to(notes, "--resume") == 1
    assert notes.read_text() == "not a run"


def test_the_estimate_counts_only_the_calls_left(tmp_path, capsys):
    out = tmp_path / "chains.jsonl"
    claude = ["--learner", "claude", "--model", "claude-haiku-5-5", "--estimate"]
    main(["chain", *claude])
    assert capsys.readouterr().err.startswith("30 calls")
    main(["chain", "--generations", "4", "--out", str(out)])
    records = [json.loads(line) for line in out.read_text().splitlines()]
    settings = {"learner": "claude", "model": "claude-haiku-5-5", "effort": "medium"}
    out.write_text("".join(json.dumps({**r, **settings}) + "\n" for r in records))
    capsys.readouterr()
    main(["chain", *claude, "--out", str(out), "--resume"])
    assert capsys.readouterr().err.startswith("18 calls")


def test_a_refused_answer_is_kept_beside_the_run(tmp_path, monkeypatch, capsys):
    class Mumbles(FailsAfter):
        def learn(self, seen, asked):
            if self.calls == 0:
                raise LearnerError("'' is not a word", "what it said")
            return super().learn(seen, asked)

    monkeypatch.setattr("radix.__main__.ExemplarLearner", lambda: Mumbles(1))
    out = tmp_path / "chains.jsonl"
    assert chain_to(out, "--start", "fusional") == 1
    where = "fusional chain 0, generation 2: '' is not a word"
    assert where in capsys.readouterr().err
    note = json.loads((tmp_path / "chains.jsonl.rejected").read_text())
    assert (note["error"], note["answer"]) == (where, "what it said")
    assert "what it said" not in out.read_text()


HARD = "ضربت موسى سلمى"  # salma did it, and musa is named first


def test_ask_marks_the_reader_in_both_languages(capsys):
    assert main(["ask", HARD, "--model", "first-noun"]) == 0
    assert capsys.readouterr().out.splitlines()[:2] == [
        f"{HARD}  musa did it: wrong, it was salma",
        "Salma hit Musa.  salma did it: right",
    ]


def test_ask_reads_a_list_and_saves_every_answer(tmp_path):
    sentences, out = tmp_path / "list.txt", tmp_path / "answers.jsonl"
    # the second one has no English twin, so it is asked in Arabic only
    sentences.write_text(f"# hard ones\n{HARD}\n\nضربت موسى عيسى\n", encoding="utf-8")
    argv = ["ask", "--file", str(sentences), "--model", "first-noun"]
    assert main([*argv, "--times", "2", "--out", str(out)]) == 0
    saved = [json.loads(line) for line in out.read_text().splitlines()]
    assert len(saved) == 6
    assert saved[0]["code"] == code_version()


def test_ask_goes_on_after_a_question_that_got_no_answer(tmp_path, monkeypatch, capsys):
    class Refuses(FirstNounReader):
        def read(self, sentence, nouns, choices):
            if sentence == HARD:
                return Answer(None, None, self.name, failed="stopped early: refusal")
            return super().read(sentence, nouns, choices)

    monkeypatch.setattr("radix.__main__.FirstNounReader", Refuses)
    out = tmp_path / "answers.jsonl"
    argv = ["ask", HARD, "ضرب موسى سلمى", "--model", "first-noun", "--out", str(out)]
    assert main(argv) == 0
    printed = capsys.readouterr().out
    assert f"{HARD}  no answer, stopped early: refusal" in printed
    assert "1 got no answer" in printed
    saved = [json.loads(line) for line in out.read_text().splitlines()]
    assert [a["right"] for a in saved] == [None, True, True, True]


def list_of(tmp_path):
    return ["ask", HARD, "ضرب موسى سلمى", "--times", "2", "--model", "first-noun"] + [
        "--out",
        str(tmp_path / "answers.jsonl"),
    ]


@pytest.mark.parametrize("answered", [1, 3, 7])
def test_a_resumed_ask_ends_up_the_same_as_an_unbroken_one(
    tmp_path, monkeypatch, capsys, answered
):
    class CutOff(FirstNounReader):
        left = answered

        def read(self, sentence, nouns, choices):
            if self.left == 0:
                raise LabError("the call failed: no connection")
            self.left -= 1
            return super().read(sentence, nouns, choices)

    argv, out = list_of(tmp_path), tmp_path / "answers.jsonl"
    main(argv)
    whole = out.read_text()
    out.unlink()

    with monkeypatch.context() as m:
        m.setattr("radix.__main__.FirstNounReader", CutOff)
        assert main(argv) == 1
    assert "--resume goes on from there" in capsys.readouterr().err
    with open(out, "a", encoding="utf-8") as f:
        f.write('{"code": "half a li')
    assert main([*argv, "--resume"]) == 0
    assert out.read_text() == whole
    assert main([*argv, "--resume"]) == 0  # nothing left to ask
    assert out.read_text() == whole


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"choices": None}, "before the choices were offered both ways round"),
        ({"model": "claude-haiku-5-5"}, "made with claude-haiku-5-5"),
        ({"prompt": "who did it?"}, "asked with other words"),
        ({"sentence": "ضرب عيسى سلمى"}, "a sentence not in this list"),
    ],
)
def test_answers_asked_another_way_are_not_mixed_in(tmp_path, capsys, change, message):
    argv, out = list_of(tmp_path), tmp_path / "answers.jsonl"
    main(argv)
    first, *rest = out.read_text().splitlines(keepends=True)
    row = {**json.loads(first), **change}
    row = {k: v for k, v in row.items() if k != "choices" or v}
    out.write_text(json.dumps(row) + "\n" + "".join(rest))
    before = out.read_text()
    assert main([*argv, "--resume"]) == 1
    assert message in capsys.readouterr().err
    assert out.read_text() == before


def test_an_old_run_can_still_be_read_but_not_added_to(tmp_path, capsys):
    folder = Path(__file__).parent.parent / "experiments" / "who-did-what"
    out = tmp_path / "old.jsonl"
    out.write_bytes((folder / "2026-12-24-helped-musa-haiku.jsonl").read_bytes())
    argv = ["ask", "ساعدت موسى ليلى", "--model", "first-noun", "--out", str(out)]
    assert main([*argv, "--resume"]) == 1
    assert "can't be mixed with new ones" in capsys.readouterr().err


def test_ask_never_writes_over_saved_answers(tmp_path, capsys):
    out = tmp_path / "answers.jsonl"
    out.write_text("paid for\n")
    assert main(["ask", HARD, "--model", "first-noun", "--out", str(out)]) == 1
    assert "already exists" in capsys.readouterr().err
    assert out.read_text() == "paid for\n"


def test_ask_checks_the_whole_list_before_asking_any_of_it(capsys):
    assert main(["ask", HARD, "ضرب موسى", "--model", "first-noun"]) == 1
    printed = capsys.readouterr()
    assert "got 2 words" in printed.err
    assert printed.out == ""


def test_ask_refuses_a_model_it_cannot_price(capsys):
    assert main(["ask", HARD, "--model", "claude-9"]) == 1
    assert "no price for claude-9" in capsys.readouterr().err


def test_lab_prints_the_report_and_the_score_it_did_not_write(
    tmp_path, monkeypatch, capsys
):
    def investigate(self, question):
        self.notebook.ask(HARD)
        return "it is always right"

    monkeypatch.setattr("radix.lab.director.new_client", object)
    monkeypatch.setattr("radix.lab.director.Director.investigate", investigate)
    out = tmp_path / "lab.jsonl"
    argv = ["lab", "why?", "--model", "first-noun", "--out", str(out)]
    assert main(argv) == 0
    printed = capsys.readouterr()
    assert printed.out.startswith("it is always right\n")
    assert "0/1" in printed.out
    assert "stops testing at $0.50 or 15 turns" in printed.err
    answer, report = [json.loads(line) for line in out.read_text().splitlines()]
    assert answer["right"] is False
    assert (report["question"], report["report"]) == ("why?", "it is always right")


def test_a_lab_that_stops_early_keeps_what_it_heard(tmp_path, monkeypatch, capsys):
    def investigate(self, question):
        self.notebook.ask(HARD)
        raise LabError("the director stopped early: refusal")

    monkeypatch.setattr("radix.lab.director.new_client", object)
    monkeypatch.setattr("radix.lab.director.Director.investigate", investigate)
    out = tmp_path / "lab.jsonl"
    assert main(["lab", "--model", "first-noun", "--out", str(out)]) == 1
    printed = capsys.readouterr()
    assert "stopped early: refusal" in printed.err
    assert "0/1" in printed.out
    assert len(out.read_text().splitlines()) == 1


def test_a_run_that_saved_nothing_leaves_no_file_behind(tmp_path, monkeypatch):
    monkeypatch.setattr("radix.lab.director.new_client", object)
    out = tmp_path / "lab.jsonl"
    argv = ["lab", "--model", "first-noun", "--budget", "0", "--out", str(out)]
    assert main(argv) == 1
    assert not out.exists()
