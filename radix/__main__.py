"""The command line.

python -m radix parse "أكل الخبز موسى"              explain both readings
python -m radix parse "أكل الخبز موسى" --without semantics
python -m radix parse "أكل الخبز موسى" --json
python -m radix compile "ضربت موسى سلمى"           print the Lisp, then the JavaScript
python -m radix run "ضربت موسى سلمى"               run it in node: salma hit musa
python -m radix chain                              iterated learning, free baseline learner
python -m radix chain --learner claude --model claude-haiku-5-5 --estimate
python -m radix ask "ضربت موسى سلمى" --model first-noun    ask a reader, and mark it
python -m radix lab --model claude-haiku-5-5       an agent investigates that model
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TextIO

from radix.compiler import to_javascript, to_lisp
from radix.compiler.run import run_sentence
from radix.lab.director import QUESTION, Director
from radix.lab.notebook import LANGUAGES, Notebook, answer_key
from radix.lab.notebook import table as score_table
from radix.lab.readers import (
    UNCLEAR,
    ClaudeReader,
    FirstNounReader,
    LabError,
    Reader,
    question,
)
from radix.simulation.chain import LearnerError
from radix.simulation.claude import ClaudeLearner, estimate
from radix.simulation.learners import ExemplarLearner
from radix.simulation.run import (
    STARTS,
    check_settings,
    code_version,
    finished,
    line,
    read_records,
    run_chains,
    table,
)
from radix.syntax import RANKING, parse
from radix.syntax.models import Parse


def main(argv: list[str] | None = None) -> int:
    args = _arguments().parse_args(argv)
    try:
        if args.command == "chain":
            return chain(args)
        if args.command == "ask":
            return ask(args)
        if args.command == "lab":
            return lab(args)
        if args.command == "compile":
            lisp = to_lisp(args.sentence)
            print(lisp)
            print(to_javascript(lisp))
            return 0
        if args.command == "run":
            print(run_sentence(args.sentence))
            return 0
        mechanisms = [m for m in RANKING if m not in args.without]
        result = parse(args.sentence, mechanisms)
    except (ValueError, OSError, LearnerError, LabError) as e:  # ParseError included
        print(f"error: {e}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(explain(result))
    return 0


def chain(args: argparse.Namespace) -> int:
    """Iterated learning: print the metrics, and save every word with --out.

    Everything that can be wrong with the request is found before the output
    file is opened, and an existing file is never written over: it may hold
    a run that was paid for.
    """
    check_settings(args.chains, args.generations, args.bottleneck)
    starts = list(dict.fromkeys(args.start or STARTS))
    about = {
        "learner": args.learner,
        "model": args.model,
        "effort": args.effort if args.learner == "claude" else None,
        "bottleneck": args.bottleneck,
    }
    records, size = _saved(args, about)
    done = finished(records)

    if args.learner == "exemplar":
        learner = ExemplarLearner()
    else:
        if not args.model:
            raise ValueError("--learner claude needs --model")
        chains = [done.get((s, i), []) for s in starts for i in range(args.chains)]
        # generation zero is made here, not asked for
        calls = sum(max(args.generations + 1 - (len(c) or 1), 0) for c in chains)
        cost = estimate(args.model, calls)
        print(f"{calls} calls to {args.model}, about ${cost:.2f}", file=sys.stderr)
        if args.estimate:
            return 0
        learner = ClaudeLearner(args.model, args.effort)

    code = code_version()
    if args.resume:
        os.truncate(args.out, size)
    # without --out the lines go nowhere, but are written the same way
    with open(args.out or os.devnull, "a", encoding="utf-8") as out:
        try:
            for record in run_chains(
                starts,
                learner,
                args.chains,
                args.generations,
                args.bottleneck,
                args.seed,
                progress=lambda text: print(text, file=sys.stderr, flush=True),
                done=done,
            ):
                # every line says how it was made, so runs can be pooled later
                record = {**about, "code": code, **record}
                if record["generation"] and isinstance(learner, ClaudeLearner):
                    record.update(learner.last_call)
                records.append(record)
                out.write(line(record))
                out.flush()
        except BaseException as e:  # Ctrl-C included
            if args.out and isinstance(e, LearnerError) and e.answer is not None:
                _keep_rejected(f"{args.out}.rejected", about, e)
            if args.out:
                print(
                    f"stopped; what finished is in {args.out}, and the same command"
                    " with --resume goes on from there",
                    file=sys.stderr,
                )
            raise
        finally:
            if isinstance(learner, ClaudeLearner):
                print(f"spent ${learner.cost:.2f}", file=sys.stderr)
    print(table(records))
    return 0


def _keep_rejected(path: str, about: dict, error: LearnerError) -> None:
    """Note an answer that was refused, beside the run and never in it."""
    note = {**about, "error": str(error), "answer": error.answer}
    with open(path, "a", encoding="utf-8") as f:
        f.write(line(note))


def _saved(args: argparse.Namespace, about: dict) -> tuple[list[dict], int]:
    """The records --resume goes on from, and the bytes they take up in --out."""
    if not args.resume:
        if args.out and os.path.exists(args.out):
            raise ValueError(
                f"{args.out} already exists; give --out a new name, or add"
                " --resume to finish that run"
            )
        return [], 0
    if not args.out:
        raise ValueError("--resume needs --out, the file to go on from")
    records, size = read_records(args.out)
    if not records:
        raise ValueError(f"{args.out} has no saved generation to go on from")
    for record in records:
        wanted = {**about, "seed": args.seed + record["chain"]}
        for name, value in wanted.items():
            if name not in record or record[name] != value:
                raise ValueError(
                    f"{args.out} was made with {name} {record.get(name)}, not {value}"
                )
    return records, size


def ask(args: argparse.Namespace) -> int:
    """Ask one reader every sentence, in Arabic and in English.

    The list is fixed before the first answer comes back, so the score is a
    fair one: nobody picked the next sentence because of the last answer.

    A question that got no answer is saved and the run goes on. If the API can't
    be reached the run stops, and --resume asks only what is still missing.
    """
    sentences = list(args.sentences)
    if args.file:
        with open(args.file, encoding="utf-8") as f:
            sentences += [s.strip() for s in f if s.strip() and s[0] != "#"]
    sentences = list(dict.fromkeys(sentences))  # --times is for asking again
    if args.times < 1:
        raise ValueError(f"--times must be at least 1, got {args.times}")
    if not sentences:
        raise ValueError("give at least one sentence, or --file")
    # a mistake in the list should be found before any of it is paid for
    twins = {s: answer_key(s)["english"] for s in sentences}

    reader = _reader(args)
    answers, size = _answered(args, reader, sentences) if args.resume else ([], None)
    with _answer_file(args.out, size) as out:
        notebook = Notebook(reader, save=_saver(out), answers=answers)
        try:
            for sentence in sentences:
                for language in LANGUAGES if twins[sentence] else ("arabic",):
                    while notebook.times_asked(sentence, language) < args.times:
                        print(_marked(notebook.ask(sentence, language)), flush=True)
        except BaseException:  # Ctrl-C included
            if args.out and notebook.answers:
                print(
                    f"stopped; what was answered is in {args.out}, and the same"
                    " command with --resume goes on from there",
                    file=sys.stderr,
                )
            raise
        finally:  # what was answered counts, even if the run stopped early
            if notebook.answers:
                print(f"\n{score_table(notebook.score())}")
            if reader.cost:
                print(f"spent ${reader.cost:.4f}", file=sys.stderr)
    return 0


def _answered(
    args: argparse.Namespace, reader: Reader, sentences: list[str]
) -> tuple[list[dict], int]:
    """The answers --resume goes on from, and the bytes they take up in --out.

    Two runs asked in different ways are two experiments, so a file is refused
    unless every answer in it was asked the way this run would ask it.
    """
    if not args.out:
        raise ValueError("--resume needs --out, the file to go on from")
    answers, size = read_records(args.out)
    if not answers:
        raise ValueError(f"{args.out} has no saved answer to go on from")
    for a in answers:
        if "choices" not in a:
            raise ValueError(
                f"{args.out} is from before the choices were offered both ways"
                " round, so its answers can't be mixed with new ones; give --out"
                " a new name"
            )
        if (a["model"], a["effort"]) != (reader.name, reader.effort):
            raise ValueError(
                f"{args.out} was made with {a['model']}, effort {a['effort']}"
            )
        if a["prompt"] and a["prompt"] != question(a["asked"], a["choices"]):
            raise ValueError(f"{args.out} was asked with other words")
        if a["sentence"] not in sentences:
            raise ValueError(f"{args.out} has a sentence not in this list")
    return answers, size


def lab(args: argparse.Namespace) -> int:
    """Let the director investigate one model, then print its report.

    The score is printed under the report and comes from the notebook, not
    from the director, so a number it got wrong can be seen.
    """
    reader = _reader(args)
    with _answer_file(args.out) as out:
        save = _saver(out)
        notebook = Notebook(reader, save=save)
        director = Director(
            notebook,
            args.director,
            budget=args.budget,
            turns=args.turns,
            progress=lambda text: print(text, file=sys.stderr, flush=True),
        )
        print(
            f"{args.director} is testing {reader.name}; it stops testing at"
            f" ${args.budget:.2f} or {args.turns} turns, and its last replies can"
            f" add up to ${director.over_budget:.2f}",
            file=sys.stderr,
        )
        try:
            report = director.investigate(args.question)
            print(report)
            save(
                {
                    "question": args.question,
                    "by": args.director,
                    "report": report,
                    "score": notebook.score(),
                    "cost": round(director.cost, 4),
                }
            )
        finally:
            if notebook.answers:
                print(f"\n{score_table(notebook.score())}")
            print(f"spent ${director.cost:.2f}", file=sys.stderr)
    return 0


def _reader(args: argparse.Namespace) -> Reader:
    if args.model == FirstNounReader.name:
        return FirstNounReader()
    return ClaudeReader(args.model, args.effort)


@contextmanager
def _answer_file(path: str | None, size: int | None = None) -> Iterator[TextIO]:
    """Open a file for answers. An existing one is never written over.

    `size` is for going on with a file: its first `size` bytes are kept, which
    leaves out half a line at the end of a run that was killed.

    A run that ends before its first answer leaves no file behind, or the same
    command would be refused the second time.
    """
    if path is None:
        with open(os.devnull, "w", encoding="utf-8") as nowhere:
            yield nowhere
        return
    if size is not None:
        os.truncate(path, size)
    else:
        try:
            Path(path).touch(exist_ok=False)
        except FileExistsError as e:
            raise ValueError(f"{path} already exists; give --out a new name") from e
    try:
        with open(path, "a", encoding="utf-8") as out:
            yield out
    finally:
        if os.path.getsize(path) == 0:
            os.remove(path)


def _saver(out: TextIO) -> Callable[[dict], None]:
    """Write each record with the commit that made it, as soon as it exists."""
    code = code_version()

    def save(record: dict) -> None:
        out.write(line({"code": code, **record}))
        out.flush()

    return save


def _marked(answer: dict) -> str:
    if answer["failed"]:
        return f"{answer['asked']}  no answer, {answer['failed']}"
    said = f"{answer['said_doer']} did it"
    if answer["said_doer"] == UNCLEAR:
        said = UNCLEAR
    mark = "right" if answer["right"] else f"wrong, it was {answer['doer']}"
    return f"{answer['asked']}  {said}: {mark}"


def explain(result: Parse) -> str:
    """A plain-text account of a parse: the outcome, then every verdict."""
    lines = [result.sentence.text, _outcome(result), ""]
    width = max(len(m) for m in RANKING)
    for reading in result.readings:
        chosen = "  (chosen)" if reading is result.best else ""
        lines.append(
            f"  subject {reading.subject.text}, object {reading.object.text}{chosen}"
        )
        for v in reading.verdicts:
            fatal = ", fatal" if v.fatal else ""
            lines.append(
                f"    {v.mechanism:<{width}}  {v.stance.value}{fatal}: {v.reason}"
            )
    return "\n".join(lines)


def _outcome(result: Parse) -> str:
    if result.best is None:
        return f"{result.status.value}: no reading wins"
    return (
        f"{result.status.value} by {result.decided_by}: "
        f"{result.best.subject.text} is the subject, {result.best.object.text} the object"
    )


def _arguments() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="radix")
    commands = parser.add_subparsers(dest="command", required=True)

    p = commands.add_parser("parse", help="explain who did what, and why")
    p.add_argument("sentence")
    p.add_argument(
        "--without",
        action="append",
        default=[],
        choices=RANKING,
        help="turn a mechanism off (repeatable)",
    )
    p.add_argument("--json", action="store_true", help="print the parse as JSON")

    c = commands.add_parser(
        "compile", help="compile a sentence to Lisp, then JavaScript"
    )
    c.add_argument("sentence")

    r = commands.add_parser("run", help="compile a sentence and run it in node")
    r.add_argument("sentence")

    i = commands.add_parser("chain", help="pass invented languages down a chain")
    i.add_argument("--start", action="append", choices=list(STARTS))
    i.add_argument("--learner", choices=["exemplar", "claude"], default="exemplar")
    i.add_argument("--model", help="for --learner claude, e.g. claude-haiku-5-5")
    i.add_argument("--effort", default="medium", choices=["low", "medium", "high"])
    i.add_argument("--chains", type=int, default=1)
    i.add_argument("--generations", type=int, default=10)
    i.add_argument("--bottleneck", type=int, default=24, help="words taught, of 48")
    i.add_argument("--seed", type=int, default=0)
    i.add_argument("--out", help="save every generation as JSON lines")
    i.add_argument(
        "--resume", action="store_true", help="go on with the run saved in --out"
    )
    i.add_argument("--estimate", action="store_true", help="print the cost and stop")

    a = commands.add_parser(
        "ask", help="ask a reader who did what, and mark it by the compiler"
    )
    a.add_argument("sentences", nargs="*", metavar="sentence")
    a.add_argument("--file", help="more sentences, one per line; # starts a comment")
    a.add_argument(
        "--times",
        type=int,
        default=1,
        help="ask each one this often; an even number offers both orders equally",
    )
    a.add_argument(
        "--resume", action="store_true", help="go on with the run saved in --out"
    )
    _who_is_tested(a)

    d = commands.add_parser("lab", help="let an agent investigate one model")
    d.add_argument("question", nargs="?", default=QUESTION)
    d.add_argument("--director", default="claude-opus-5-6", help="who investigates")
    d.add_argument(
        "--budget",
        type=float,
        default=0.50,
        help="dollars; testing stops there, and the report comes on top",
    )
    d.add_argument("--turns", type=int, default=15)
    _who_is_tested(d)
    return parser


def _who_is_tested(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--model",
        required=True,
        help="who is tested: first-noun (free), or a model, e.g. claude-haiku-5-5",
    )
    parser.add_argument("--effort", default="medium", choices=["low", "medium", "high"])
    parser.add_argument("--out", help="save every answer as JSON lines")


if __name__ == "__main__":
    sys.exit(main())
