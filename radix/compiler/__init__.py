"""The whole compiler: an Arabic sentence in, JavaScript out."""

from __future__ import annotations

from radix.compiler.to_javascript import to_javascript
from radix.compiler.to_lisp import to_lisp


def compile_sentence(sentence: str) -> str:
    """Run stage 1 (Arabic to Lisp), then stage 2 (Lisp to JavaScript)."""
    return to_javascript(to_lisp(sentence))


__all__ = ["compile_sentence", "to_javascript", "to_lisp"]
