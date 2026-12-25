"""The server the experiments send their results to.

uvicorn api.main:app        writes results.db, or the file RADIX_DB names

A page sends one submission: an id it made up, and one row per trial. The id
is what makes sending twice safe. A page that never heard back can send the
same submission again, and it is still stored once.

/results takes the shape experiment. /games takes experiments played in game/,
and refuses all of them unless RADIX_SAVE_GAMES is "yes": turn it on only for a
study whose ethics board has approved it.

CORS keeps other websites' pages from posting here. It is not a login: anyone
can still send made-up results from a script, so this needs a rate limit and
some way to know participants before it is used for a real study.
"""

import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, model_validator

from api import games

app = FastAPI()

# only the live game (and a local copy) may send results
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://rhasanein.github.io",
        "http://localhost:5500",  # experiment/
        "http://localhost:5173",  # game/, from npm run dev
    ],
    allow_methods=["POST"],
    allow_headers=["*"],
)

DB = os.environ.get("RADIX_DB", "results.db")
SAVE_GAMES = os.environ.get("RADIX_SAVE_GAMES") == "yes"

# What experiment/game.js shows: each outline with each texture is the target
# of one trial, and every trial has three options.
TARGETS = ("wavy-stripes", "wavy-dots", "spiky-stripes", "spiky-dots")
OPTIONS = 3
DAY = 24 * 60 * 60 * 1000  # in ms; no answer takes longer


class Row(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: Literal["arabic", "english", "other"]
    trial: int = Field(ge=1, le=len(TARGETS))
    target: Literal[TARGETS]
    choice: Literal["outline", "texture", "neither"]
    position: int = Field(ge=1, le=OPTIONS)
    ms: int = Field(ge=0, le=DAY)


class Submission(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    rows: list[Row]

    @model_validator(mode="after")
    def one_whole_session(self):
        """The rows are one person's session: every trial and target once."""
        trials = sorted(r.trial for r in self.rows)
        if trials != list(range(1, len(TARGETS) + 1)):
            raise ValueError(f"expected trials 1 to {len(TARGETS)} once each")
        if {r.target for r in self.rows} != set(TARGETS):
            raise ValueError("expected each target once")
        if len({r.language for r in self.rows}) != 1:
            raise ValueError("expected one language for the whole session")
        return self


def connect() -> sqlite3.Connection:
    db = sqlite3.connect(DB)
    db.execute(
        """
        create table if not exists results (
            session text, received_at text, language text,
            trial integer, target text, choice text, position integer, ms integer
        )
        """
    )
    # the database itself refuses a second copy of a session, so two requests
    # arriving at the same moment can't both be stored
    db.execute(
        "create unique index if not exists one_row_per_trial on results (session, trial)"
    )
    return db


@app.get("/health")
def health():
    """Up, and able to open the file results go to. On a host whose volume is
    missing, a server that only said "up" would lose every session."""
    try:
        connect().close()
    except sqlite3.OperationalError as e:
        raise HTTPException(503, f"can't open {DB}: {e}") from None
    return {"status": "ok"}


@app.post("/results")
def save_results(submission: Submission):
    session = str(submission.id)
    received_at = datetime.now(timezone.utc).isoformat()
    rows = sorted(
        (r.language, r.trial, r.target, r.choice, r.position, r.ms)
        for r in submission.rows
    )
    with closing(connect()) as db:
        try:
            with db:  # one transaction: every row is stored, or none
                db.executemany(
                    "insert into results values (?, ?, ?, ?, ?, ?, ?, ?)",
                    [(session, received_at, *row) for row in rows],
                )
        except sqlite3.IntegrityError:
            stored = db.execute(
                "select language, trial, target, choice, position, ms"
                " from results where session = ? order by trial",
                (session,),
            ).fetchall()
            if stored != rows:
                raise HTTPException(
                    409, "this id was already used for other results"
                ) from None
    return {"saved": len(rows), "session": session}


@app.post("/games")
def save_game(game: games.Game):
    if not SAVE_GAMES:
        raise HTTPException(403, "this server is not saving games")
    if not games.save(DB, game):
        raise HTTPException(409, "this id was already used for another game")
    return {"saved": len(game.answers), "id": str(game.id)}
