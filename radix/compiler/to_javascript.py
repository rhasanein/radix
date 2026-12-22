"""Stage 2: a Lisp form in, one JavaScript call out.

The form is the one stage 1 writes, a verb followed by keyword/value pairs:

    (hit :agent salma :patient musa)  ->  hit({agent: salma, patient: musa});

The keywords become the keys of one object argument, so each role keeps its
name in JavaScript and the order it was written in stops mattering, the same
way it stops mattering in the Arabic. Values are bare identifiers: whatever
runs the output defines `hit`, `salma` and `musa`.

A value can also be a form, so a sentence can sit inside a sentence. The
inner form becomes a call inside the outer call's argument:

    (say :agent musa :message (hit :agent salma :patient isa))
    ->  say({agent: musa, message: hit({agent: salma, patient: isa})});
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_IDENTIFIER = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*")

# Words JavaScript keeps for itself, modules and strict mode included. They
# look like identifiers, but nothing can be named `class`, so `class({})` is
# not a program. They are fine as keys: `{class: musa}` is.
RESERVED = frozenset(
    """
    await break case catch class const continue debugger default delete do else
    enum export extends false finally for function if implements import in
    instanceof interface let new null package private protected public return
    static super switch this throw true try typeof var void while with yield
    """.split()  # noqa: SIM905
)

# How deep forms can nest. Reading and writing a form both recurse, so without
# a limit a long enough text would run Python out of stack.
MAX_DEPTH = 100

# A token is a parenthesis or a run of anything that is not a parenthesis
# or whitespace, so "(hit :agent salma)" splits the same with or without
# spaces next to the parentheses.
_TOKEN = re.compile(r"[()]|[^\s()]+")


def tokenize(lisp: str) -> list[str]:
    """Split a form into parentheses and words, dropping the whitespace."""
    return _TOKEN.findall(lisp)


@dataclass(frozen=True)
class Form:
    """`(name :key value ...)`, where each value is a word or another form."""

    name: str
    args: dict[str, Node]


Node = str | Form


def read(lisp: str) -> Form:
    """Read one form, nested forms included, into a tree.

    Raises ValueError, naming the problem, for anything that is not exactly
    one well-formed form.
    """
    tokens = tokenize(lisp)
    if not tokens or tokens[0] != "(":
        raise ValueError(f"not a form: {lisp!r}")
    form, end = _read_form(tokens, 0, 1)
    if end != len(tokens):
        raise ValueError(f"unexpected {tokens[end]!r} after the form")
    return form


def _read_form(tokens: list[str], i: int, depth: int) -> tuple[Form, int]:
    """Read the form whose "(" is tokens[i]; return it and the index after its ")"."""
    if depth > MAX_DEPTH:
        raise ValueError(f"forms nest more than {MAX_DEPTH} deep")
    i += 1
    if _at(tokens, i) == ")":
        raise ValueError("empty form")
    name = _word(tokens, i)
    i += 1

    args: dict[str, Node] = {}
    while _at(tokens, i) != ")":
        key = _at(tokens, i)
        if not key.startswith(":"):
            raise ValueError(f"expected a keyword, got {key!r}")
        label = _key(key[1:])
        if label in args:
            raise ValueError(f"keyword :{label} given twice")
        i += 1

        if _at(tokens, i) == ")":
            raise ValueError(f"keyword :{label} without a value")
        if tokens[i] == "(":
            args[label], i = _read_form(tokens, i, depth + 1)
        else:
            args[label] = _word(tokens, i)
            i += 1
    return Form(name, args), i + 1


def _at(tokens: list[str], i: int) -> str:
    """The token at i, or an error if the text ran out before a form closed."""
    if i >= len(tokens):
        raise ValueError("missing ')' at the end")
    return tokens[i]


def _word(tokens: list[str], i: int) -> str:
    token = _at(tokens, i)
    if token == "(":
        raise ValueError("expected a word, got a form")
    if token in RESERVED:
        raise ValueError(f"{token!r} is a reserved word in JavaScript")
    return _identifier(token)


def _key(word: str) -> str:
    # {__proto__: x} sets the object's prototype instead of adding a key, so
    # the role would vanish from the program.
    if word == "__proto__":
        raise ValueError("__proto__ cannot be a keyword")
    return _identifier(word)


def _identifier(word: str) -> str:
    if not _IDENTIFIER.fullmatch(word):
        raise ValueError(f"not a JavaScript identifier: {word!r}")
    return word


def to_javascript(lisp: str) -> str:
    """Compile one Lisp form into one JavaScript statement."""
    return f"{emit(read(lisp))};"


def emit(node: Node) -> str:
    """Write a word as itself and a form as a call, its inner forms first."""
    if isinstance(node, str):
        return node
    fields = ", ".join(f"{label}: {emit(value)}" for label, value in node.args.items())
    return f"{node.name}({{{fields}}})"
