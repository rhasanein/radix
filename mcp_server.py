"""The compiler as an MCP server, so an AI app can use it as a tool.

The app starts this file, asks what tools it has, and calls them by name. It
never sees the code: a tool's name, its docstring and its type hints are all it
has to go on, so they are written for a model to read.

It needs python 3.11 or newer, because the MCP library does.
"""

from __future__ import annotations

import functools
import logging
import time
from collections.abc import Callable
from typing import Any

from mcp.server import MCPServer

from radix.lab.director import vocabulary
from radix.lab.tools import who_did_what

mcp = MCPServer("radix")
log = logging.getLogger("radix.mcp")


def logged(tool: Callable[..., Any]) -> Callable[..., Any]:
    """Log each call to `tool`: whether it worked, and how long it took.

    The log goes to stderr. The app reads the server's answers from stdout, so
    anything else printed there can break the connection. The sentence itself
    is left out: it belongs to whoever typed it.
    """

    @functools.wraps(tool)  # keeps the name, docstring and hints the app is shown
    def timed(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        outcome = "crashed"
        try:
            result = tool(*args, **kwargs)
            unread = isinstance(result, dict) and "error" in result
            outcome = "couldn't read it" if unread else "ok"
            return result
        finally:
            ms = (time.perf_counter() - start) * 1000
            log.info("%s: %s, %.1f ms", tool.__name__, outcome, ms)

    return timed


@mcp.tool()
@logged
def parse_sentence(sentence: str) -> dict[str, Any]:
    """Say who did what to whom in a short Arabic sentence, and which clue decided.

    The sentence is one past-tense verb and two nouns, in any order, such as
    ضربت موسى سلمى. The verb takes a final ت when the doer is feminine. Only the
    words in `known_words` can be read. The answer comes from grammar rules, not a
    guess. If the sentence can't be read, the result has an "error" that says why.
    """
    return who_did_what(sentence)


@mcp.tool()
@logged
def known_words() -> str:
    """List every Arabic verb and noun `parse_sentence` can read, with its meaning.

    Each verb also says what kinds of noun make sense as its doer and receiver.
    Call this before writing a sentence of your own.
    """
    return vocabulary()


if __name__ == "__main__":
    mcp.run()
