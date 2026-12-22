"""The results server: what it stores, what it refuses, and sending twice."""

from __future__ import annotations

import re
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api import main

ID = "3f0c1f0e-6a53-4a4e-9a0b-0d7f5a1c2b3d"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB", str(tmp_path / "results.db"))
    return TestClient(main.app)


def submission(id=ID, **changes):
    """A whole session, with `changes` made to its first row."""
    rows = [
        {
            "language": "arabic",
            "trial": trial,
            "target": target,
            "choice": "texture",
            "position": 2,
            "ms": 900,
        }
        for trial, target in enumerate(main.TARGETS, 1)
    ]
    rows[0].update(changes)
    return {"id": id, "rows": rows}


def stored():
    with closing(sqlite3.connect(main.DB)) as db:
        return db.execute("select * from results order by session, trial").fetchall()


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_health_fails_when_results_have_nowhere_to_go(client, monkeypatch):
    # as on a host where the volume was never mounted
    monkeypatch.setattr(main, "DB", "/no-such-volume/results.db")
    response = client.get("/health")
    assert response.status_code == 503
    assert "/no-such-volume/results.db" in response.json()["detail"]


def test_a_session_is_stored_a_row_per_trial(client):
    response = client.post("/results", json=submission())
    assert response.status_code == 200
    assert response.json() == {"saved": 4, "session": ID}
    session, received_at, *answer = stored()[0]
    assert session == ID
    assert received_at
    assert answer == ["arabic", 1, "wavy-stripes", "texture", 2, 900]
    assert len(stored()) == 4


def test_sending_twice_stores_once(client):
    first = client.post("/results", json=submission())
    again = client.post("/results", json=submission())
    assert again.status_code == 200
    assert again.json() == first.json()
    assert len(stored()) == 4


def test_two_people_with_the_same_answers_are_two_sessions(client):
    other = "9b2d7c44-1f0a-4c55-8a55-3f1d2e4b5a60"
    client.post("/results", json=submission())
    client.post("/results", json=submission(id=other))
    assert len(stored()) == 8


def test_an_id_cannot_be_reused_for_other_answers(client):
    client.post("/results", json=submission())
    response = client.post("/results", json=submission(choice="outline"))
    assert response.status_code == 409
    assert {row[5] for row in stored()} == {"texture"}


@pytest.mark.parametrize(
    "change",
    [
        {"trial": -1},
        {"trial": 5},
        {"trial": 2},  # so trial 2 comes twice and trial 1 never
        {"ms": -1},
        {"ms": 10**30},  # more than sqlite can hold
        {"position": 0},
        {"position": 99},
        {"target": "square-dots"},
        {"target": "spiky-dots"},  # so one target comes twice
        {"choice": "both"},
        {"language": "english"},  # the other rows say arabic
        {"name": "someone"},
    ],
)
def test_a_bad_row_is_refused_and_nothing_is_stored(client, change):
    assert client.post("/results", json=submission(**change)).status_code == 422
    client.post("/results", json=submission())  # the table exists only after a save
    assert len(stored()) == 4


@pytest.mark.parametrize("rows", [0, 3])
def test_part_of_a_session_is_refused(client, rows):
    body = submission()
    body["rows"] = body["rows"][:rows]
    assert client.post("/results", json=body).status_code == 422


def test_an_id_has_to_be_a_uuid(client):
    assert client.post("/results", json=submission(id="me")).status_code == 422


def test_the_targets_are_the_ones_the_experiment_shows():
    # The page and the server each write the targets down. If the page gained
    # one, the server would refuse every session, so read them off the page.
    page = Path(main.__file__).parent.parent / "experiment" / "game.js"
    source = page.read_text(encoding="utf-8")
    shapes = re.search(r"const SHAPES = \{(.*)\}", source)[1]
    textures = re.search(r"const TEXTURES = \[(.*)\]", source)[1]
    assert set(main.TARGETS) == {
        f"{shape}-{texture}"
        for shape in re.findall(r"(\w+):", shapes)
        for texture in re.findall(r"\w+", textures)
    }
