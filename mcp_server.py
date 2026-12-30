"""The compiler as an MCP server, so an AI app can use it as a tool.

The app starts this file, asks what tools it has, and calls them by name. It
never sees the code: a tool's name, its docstring and its type hints are all it
has to go on, so they are written for a model to read.

It needs python 3.11 or newer, because the MCP library does.
"""

from __future__ import annotations

from typing import Any

from mcp.server import MCPServer

from radix.lab.director import vocabulary
from radix.lab.tools import who_did_what

mcp = MCPServer("radix")


@mcp.tool()
def parse_sentence(sentence: str) -> dict[str, Any]:
    """Say who did what to whom in a short Arabic sentence, and which clue decided.

    The sentence is one past-tense verb and two nouns, in any order, such as
    ضربت موسى سلمى. The verb takes a final ت when the doer is feminine. Only the
    words in `known_words` can be read. The answer comes from grammar rules, not a
    guess. If the sentence can't be read, the result has an "error" that says why.
    """
    return who_did_what(sentence)


@mcp.tool()
def known_words() -> str:
    """List every Arabic verb and noun `parse_sentence` can read, with its meaning.

    Each verb also says what kinds of noun make sense as its doer and receiver.
    Call this before writing a sentence of your own.
    """
    return vocabulary()


if __name__ == "__main__":
    mcp.run()
