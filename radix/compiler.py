"""The whole compiler: an Arabic sentence in, JavaScript out."""

from __future__ import annotations

from radix.roles import find_roles
from radix.to_javascript import to_javascript


def compile_sentence(sentence: str) -> str:
    """Run stage 1 (Arabic to Lisp), then stage 2 (Lisp to JavaScript)."""
    return to_javascript(find_roles(sentence))
