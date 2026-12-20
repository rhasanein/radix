"""The command line.

python -m radix parse "أكل الخبز موسى"              explain both readings
python -m radix parse "أكل الخبز موسى" --without semantics
python -m radix parse "أكل الخبز موسى" --json
python -m radix compile "ضربت موسى سلمى"           print the Lisp, then the JavaScript
python -m radix run "ضربت موسى سلمى"               run it in node: salma hit musa
"""

from __future__ import annotations

import argparse
import json
import sys

from radix.compiler import to_javascript, to_lisp
from radix.compiler.run import run_sentence
from radix.syntax import RANKING, parse
from radix.syntax.models import Parse


def main(argv: list[str] | None = None) -> int:
    args = _arguments().parse_args(argv)
    try:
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
    except ValueError as e:  # ParseError included
        print(f"error: {e}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(explain(result))
    return 0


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
    return parser


if __name__ == "__main__":
    sys.exit(main())
