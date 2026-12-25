"""The game's two invented languages are the ones Claude was given."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
RUN = ROOT / "experiments/iterated-learning/2026-12-20-haiku-bottleneck12.jsonl"
PERSON = {"1": "first person", "2": "second person", "3": "third person"}
NUMBER = {"sg": "singular", "pl": "plural"}


@pytest.mark.parametrize("start", ["agglutinative", "fusional"])
def test_the_game_speaks_the_language_chain_1_started_from(start):
    lines = map(json.loads, RUN.read_text(encoding="utf-8").splitlines())
    given = next(
        line["words"]
        for line in lines
        if (line["start"], line["chain"], line["generation"]) == (start, 1, 0)
    )

    file = ROOT / "game/languages" / f"{start}-1.json"
    language = json.loads(file.read_text(encoding="utf-8"))
    words = {}
    for verb, root in language["roots"].items():
        for cell in root["forms"]:
            person, number, tense = re.fullmatch(r"(\d)(sg|pl)-(\w+)", cell).groups()
            meaning = f"{verb}, {PERSON[person]} {NUMBER[number]}, {tense}"
            pattern = language["patterns"][cell]
            words[meaning] = pattern.replace("123", root["letters"])
    assert words == given
