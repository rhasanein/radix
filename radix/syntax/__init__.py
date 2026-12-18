"""The parser: which noun in an Arabic sentence is the subject, and why."""

from radix.syntax.parser import RANKING, ParseError, parse

__all__ = ["RANKING", "ParseError", "parse"]
