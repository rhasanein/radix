"""The page at try/: the files it fetches, and what it asks the compiler."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
ASK = (
    "import sys; sys.path[:0] = ['.', 'try']; import json, answer;"
    " print(json.dumps([json.loads(answer.look(s, c)) for s, c in"
    " json.loads(sys.stdin.read())]))"
)


def look(tmp_path, *asked):
    """Ask from a folder holding only what the page fetches, as a browser does.

    A file missing from files.json works everywhere except on the page, so it
    has to be missed here."""
    for name in json.loads((ROOT / "try/files.json").read_text()):
        copy = tmp_path / name
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, copy)
    done = subprocess.run(
        [sys.executable, "-I", "-c", ASK],
        cwd=tmp_path,
        input=json.dumps(asked),
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_switching_a_clue_off_can_change_the_answer(tmp_path):
    sentence = "ضربت موسى سلمى"
    every = ["case", "semantics", "agreement", "word_order"]
    on, off, none, bad = look(
        tmp_path,
        [sentence, every],
        [sentence, ["word_order"]],
        [sentence, []],
        ["ضربت", every],
    )
    assert on["decided_by"] == "agreement"
    assert on["program"] == "hit({agent: salma, patient: musa});"
    assert off["readings"][off["best"]]["english"] == "Musa hit Salma."
    assert none["status"] == "ambiguous"
    assert none["program"] is None
    assert bad == {"error": "expected a verb and two nouns, got 1 words"}
