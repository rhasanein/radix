"""`python -m radix "ضربت موسى سلمى"` prints the Lisp form, then the JavaScript."""

from __future__ import annotations

import sys

from radix.roles import find_roles
from radix.to_javascript import to_javascript


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print('usage: python -m radix "<verb> <noun> <noun>"', file=sys.stderr)
        return 2

    try:
        lisp = find_roles(args[0])
    except KeyError as e:
        print(f"unknown word: {e.args[0]}", file=sys.stderr)
        return 1
    except ValueError:
        print("expected three words: a verb and two nouns", file=sys.stderr)
        return 1

    print(lisp)
    print(to_javascript(lisp))
    return 0


if __name__ == "__main__":
    sys.exit(main())
