"""Games sent to the results server: off by default, whole, and stored once."""

from __future__ import annotations

import sqlite3
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from api import main

ID = "3f0c1f0e-6a53-4a4e-9a0b-0d7f5a1c2b3d"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB", str(tmp_path / "results.db"))
    monkeypatch.setattr(main, "SAVE_GAMES", True)
    return TestClient(main.app)


def attempt(stop="one", chose="gok-ti", number=1, **changes):
    row = {
        "experiment": "new-forms",
        "language": "fusional-1",
        "stop": stop,
        "kind": "write",
        "ask": "I walk",
        "answer": "gok-ti",
        "chose": chose,
        "right": chose == "gok-ti",
        "try": number,
        "ms": 900,
    }
    return row | changes


def game(*answers, id=ID):
    whole = [attempt(chose="gok-be"), attempt(number=2), attempt("two")]
    return {"id": id, "answers": list(answers) or whole}


def stored(what="stop, chose, was_right, try_number"):
    with closing(sqlite3.connect(main.DB)) as db:
        query = f"select {what} from game_answers order by game, position"
        return db.execute(query).fetchall()


def test_a_server_that_was_not_told_to_save_games_refuses_them(client, monkeypatch):
    monkeypatch.setattr(main, "SAVE_GAMES", False)
    assert client.post("/games", json=game()).status_code == 403


def test_a_game_is_stored_a_row_per_try_in_order(client):
    response = client.post("/games", json=game())
    assert response.json() == {"saved": 3, "id": ID}
    assert stored() == [
        ("one", "gok-be", 0, 1),
        ("one", "gok-ti", 1, 2),
        ("two", "gok-ti", 1, 1),
    ]


def test_sending_a_game_again_stores_it_once(client):
    for _ in range(2):
        assert client.post("/games", json=game()).status_code == 200
    assert len(stored()) == 3


def test_an_id_belongs_to_one_game(client):
    client.post("/games", json=game())
    other = game(attempt("three"))
    assert client.post("/games", json=other).status_code == 409
    assert len(stored()) == 3


@pytest.mark.parametrize(
    "answers",
    [
        [attempt(right=False)],  # marked wrong, though it is the answer
        [attempt(chose="gok-be")],  # never got to the right answer
        [attempt(), attempt(number=2)],  # went on after the right answer
        [attempt(number=2)],  # the first try is missing
        [attempt("one"), attempt("two"), attempt("one")],  # one stop twice
        [attempt("one"), attempt("two", experiment="gammo")],
        [attempt(language="../secret")],
        [attempt(ms=-1)],
        [attempt(chose="x" * 501)],
        [attempt(name="Musa")],  # nothing the page doesn't write
    ],
)
def test_what_could_not_be_a_game_is_refused(client, answers):
    assert client.post("/games", json=game(*answers)).status_code == 422
