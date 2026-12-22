"""The command line: what `python -m radix` prints, and how it fails."""

from __future__ import annotations

import json
import shutil

import pytest

from radix.__main__ import main
from radix.simulation.learners import ExemplarLearner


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
