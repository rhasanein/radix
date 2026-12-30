"""The MCP server, called the way an AI app calls it but in memory."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import pytest

# the MCP library needs python 3.11, and the rest of radix still runs on 3.10
pytest.importorskip("mcp")

from mcp import Client

from mcp_server import mcp
from radix.syntax.lexicon import default_lexicon


def call(tool: str, **arguments: Any) -> Any:
    async def ask() -> Any:
        async with Client(mcp) as client:
            return await client.call_tool(tool, arguments)

    return asyncio.run(ask())


def test_the_answer_comes_back_through_the_server():
    answer = call("parse_sentence", sentence="ضربت موسى سلمى").structured_content
    assert (answer["doer"], answer["receiver"]) == ("salma", "musa")
    assert answer["decided_by"] == "agreement"


def test_a_sentence_it_cant_read_comes_back_as_a_reason():
    answer = call("parse_sentence", sentence="hello there").structured_content
    assert answer["error"] == "expected a verb and two nouns, got 2 words"


def test_every_word_the_compiler_knows_is_listed():
    listed = call("known_words").content[0].text.split()
    lexicon = default_lexicon()
    for entry in (*lexicon.verbs, *lexicon.nouns):
        assert entry.word in listed


def test_each_call_is_logged_without_the_sentence(caplog):
    caplog.set_level(logging.INFO, logger="radix.mcp")
    call("parse_sentence", sentence="ضربت موسى سلمى")
    call("parse_sentence", sentence="hello there")
    lines = [r.getMessage() for r in caplog.records if r.name == "radix.mcp"]
    assert [line.rsplit(", ", 1)[0] for line in lines] == [
        "parse_sentence: ok",
        "parse_sentence: couldn't read it",
    ]
    assert all(line.endswith(" ms") for line in lines)
