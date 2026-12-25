"""Finished games: what counts as one, and where it is kept.

A game is every try a player made at an experiment's puzzles, in order, under
an id the page made up. As with the shape experiment, the id makes sending
twice safe: a page that never heard back can send the same game again.
"""

import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from itertools import groupby
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Name = Annotated[str, StringConstraints(pattern=r"^[a-z0-9-]+$", max_length=100)]
Text = Annotated[str, StringConstraints(min_length=1, max_length=500)]
DAY = 24 * 60 * 60 * 1000  # in ms; no answer takes longer


class Try(BaseModel):
    """One answer picked, as game/src/lib/progress.svelte.ts writes it."""

    model_config = ConfigDict(extra="forbid", strict=True)

    experiment: Name
    language: Name
    stop: Text
    kind: Literal["read", "write"]
    ask: Text
    answer: Text
    chose: Text
    right: bool
    number: int = Field(alias="try", ge=1)
    ms: int = Field(ge=0, le=DAY)

    @model_validator(mode="after")
    def marked_fairly(self):
        if self.right != (self.chose == self.answer):
            raise ValueError("right means the answer was chosen")
        return self


class Game(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    answers: list[Try] = Field(min_length=1, max_length=1000)

    @model_validator(mode="after")
    def one_whole_game(self):
        """Stop by stop, each tried until it was right and then left."""
        if len({a.experiment for a in self.answers}) != 1:
            raise ValueError("expected one experiment for the whole game")
        stops = []
        for stop, tries in groupby(self.answers, key=lambda a: a.stop):
            tries = list(tries)
            stops.append(stop)
            if [a.number for a in tries] != list(range(1, len(tries) + 1)):
                raise ValueError(f"the tries at {stop} are not counted from 1")
            if [a.right for a in tries] != [False] * (len(tries) - 1) + [True]:
                raise ValueError(f"expected {stop} to end at its first right answer")
        if len(set(stops)) != len(stops):
            raise ValueError("expected each stop once")
        return self


COLUMNS = "language, stop, kind, ask, answer, chose, was_right, try_number, ms"


def connect(path: str) -> sqlite3.Connection:
    db = sqlite3.connect(path)
    # the id is the key, so the database itself refuses a second copy
    db.execute(
        "create table if not exists games"
        " (id text primary key, received_at text, experiment text)"
    )
    db.execute(
        """
        create table if not exists game_answers (
            game text references games (id), position integer,
            language text, stop text, kind text, ask text, answer text,
            chose text, was_right integer, try_number integer, ms integer,
            primary key (game, position)
        )
        """
    )
    return db


def save(path: str, game: Game) -> bool:
    """Store a game. False if its id was already used for a different one."""
    id = str(game.id)
    experiment = game.answers[0].experiment
    rows = [
        (a.language, a.stop, a.kind, a.ask, a.answer, a.chose, a.right, a.number, a.ms)
        for a in game.answers
    ]
    with closing(connect(path)) as db:
        try:
            with db:  # one transaction: the whole game is stored, or nothing
                now = datetime.now(timezone.utc).isoformat()
                db.execute("insert into games values (?, ?, ?)", (id, now, experiment))
                db.executemany(
                    "insert into game_answers values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    [(id, position, *row) for position, row in enumerate(rows, 1)],
                )
            return True
        except sqlite3.IntegrityError:
            query = (
                f"select {COLUMNS} from game_answers where game = ? order by position"
            )
            stored = db.execute(query, (id,)).fetchall()
            kept = db.execute("select experiment from games where id = ?", (id,))
            return stored == rows and kept.fetchone() == (experiment,)
