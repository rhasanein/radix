"""The balanced list: written by its script, and even across the clues."""

from __future__ import annotations

import runpy
from collections import Counter
from pathlib import Path

from radix.lab.notebook import answer_key

FOLDER = Path(__file__).parent.parent / "experiments" / "balanced"


def test_the_list_is_what_the_script_writes():
    script = runpy.run_path(str(FOLDER / "make_list.py"))
    assert script["LIST"].read_text(encoding="utf-8") == script["make_list"]()


def test_every_combination_of_clues_is_there():
    sentences, cell = {}, None
    for line in (FOLDER / "sentences.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            cell = line
        else:
            assert line not in sentences
            sentences[line] = cell
    assert Counter(Counter(sentences.values()).values()) == {20: 25, 5: 2}
    assert all(answer_key(s)["doer"] for s in sentences)
