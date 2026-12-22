import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

# only the live game (and a local copy) may send results
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://rhasanein.github.io", "http://localhost:5500"],
    allow_methods=["POST"],
    allow_headers=["*"],
)

DB = "results.db"


def setup():
    with sqlite3.connect(DB) as db:
        db.execute(
            """
            create table if not exists results (
                session text, received_at text, language text,
                trial integer, target text, choice text, position integer, ms integer
            )
            """
        )


setup()


class Row(BaseModel):
    language: Literal["arabic", "english", "other"]
    trial: int
    target: str
    choice: Literal["outline", "texture", "neither"]
    position: int
    ms: int


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/results")
def save_results(rows: list[Row]):
    session = str(uuid.uuid4())
    received_at = datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(DB) as db:
        db.executemany(
            "insert into results values (?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    session,
                    received_at,
                    r.language,
                    r.trial,
                    r.target,
                    r.choice,
                    r.position,
                    r.ms,
                )
                for r in rows
            ],
        )
    return {"saved": len(rows), "session": session}
