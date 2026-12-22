"""Run a set of chains and keep every generation as one JSON line."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable, Iterable, Iterator, Mapping
from pathlib import Path
from typing import Any

from radix.morphology.generator import generate_languages
from radix.morphology.languages import AGGLUTINATIVE, FUSIONAL, INTERMEDIATE
from radix.simulation.chain import Generation, Learner, LearnerError, pass_down
from radix.simulation.meanings import all_meanings, speak
from radix.simulation.metrics import measure

STARTS = {
    "agglutinative": AGGLUTINATIVE,
    "intermediate": INTERMEDIATE,
    "fusional": FUSIONAL,
}


def check_settings(chains: int, generations: int, bottleneck: int) -> None:
    """Raise ValueError for a run that can't be done, before it touches anything."""
    if chains < 1:
        raise ValueError(f"chains must be at least 1, got {chains}")
    if generations < 1:
        raise ValueError(f"generations must be at least 1, got {generations}")
    words = len(all_meanings())
    if not 1 <= bottleneck <= words:
        raise ValueError(f"bottleneck must be 1 to {words}, got {bottleneck}")


# The finished generations of each chain, by start and chain number.
Done = Mapping[tuple[str, int], list[Generation]]


def code_version() -> str | None:
    """The commit this code is at, "-dirty" if edited since; None outside git.

    The prompt and the metrics live in the code, so a saved line that names
    its commit can be traced back to both.
    """
    try:
        done = subprocess.run(
            ["git", "describe", "--always", "--dirty", "--exclude=*"],
            cwd=Path(__file__).parent,
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return done.stdout.strip()


def run_chains(
    starts: list[str],
    learner: Learner,
    chains: int,
    generations: int,
    bottleneck: int,
    seed: int,
    progress: Callable[[str], None] | None = None,
    done: Done | None = None,
) -> Iterator[dict[str, Any]]:
    """Every generation of every chain, as a flat record.

    Chain i of every start uses seed + i, so the three starting languages in
    a chain share their stems and the random choices of who is taught what.
    They never share a suffix. Each record comes out as soon as its learner
    has answered, so a run that stops halfway keeps every generation it
    finished; `progress` gets a line for each. Generations in `done`, read
    back by `finished`, are skipped.
    """
    done = done or {}
    for i in range(chains):
        languages = generate_languages(seed + i, {s: STARTS[s] for s in starts})
        for start in starts:
            words = speak(languages[start], seed + i)
            saved = done.get((start, i), [])
            before = saved[-1] if saved else None
            try:
                for g in pass_down(
                    words, learner, generations, bottleneck, seed + i, saved
                ):
                    if progress and g.number:
                        progress(
                            f"{start} chain {i}: generation {g.number} of {generations}"
                        )
                    yield {
                        "start": start,
                        "chain": i,
                        "seed": seed + i,
                        **measure(g, before),
                        "seen": sorted(m.describe() for m in g.seen),
                        "words": {m.describe(): w for m, w in g.words.items()},
                    }
                    before = g
            except LearnerError as e:
                where = f"{start} chain {i}, generation {before.number + 1}"
                raise LearnerError(f"{where}: {e}", e.answer) from e


def read_records(path: str) -> tuple[list[dict[str, Any]], int]:
    """The records in a saved run, and how many bytes their lines take up.

    A run killed while writing can leave half a line at the end. It is not a
    record, and the byte count says where to cut the file before adding more.
    """
    with open(path, "rb") as f:
        data = f.read()
    size = data.rfind(b"\n") + 1
    return [json.loads(text) for text in data[:size].splitlines()], size


def finished(records: Iterable[dict[str, Any]]) -> Done:
    """Turn saved records back into the generations they were made from."""
    meanings = {m.describe(): m for m in all_meanings()}
    done: dict[tuple[str, int], list[Generation]] = {}
    for r in records:
        chain = done.setdefault((r["start"], r["chain"]), [])
        if r["generation"] != len(chain):
            raise ValueError(
                f"{r['start']} chain {r['chain']} has generation {r['generation']}"
                f" where {len(chain)} should be"
            )
        # only the meanings are saved; the words are the previous generation's
        seen = {meanings[m]: chain[-1].words[meanings[m]] for m in r["seen"]}
        words = {meanings[m]: word for m, word in r["words"].items()}
        chain.append(Generation(r["generation"], seen, words))
    return done


def table(records: list[dict[str, Any]]) -> str:
    """The metrics as aligned text, one line per generation."""
    columns = ["start", "chain", "generation", "compositionality", "topsim"]
    columns += ["distinct_words"]
    columns += ["endings", "unseen_accuracy", "transmission_error"]
    widths = [13 if c == "start" else max(len(c), 6) for c in columns]
    lines = ["  ".join(f"{c:>{w}}" for c, w in zip(columns, widths))]
    for r in records:
        cells = (_cell(r.get(c, "")) for c in columns)
        lines.append("  ".join(f"{v:>{w}}" for v, w in zip(cells, widths)))
    return "\n".join(lines)


def line(record: dict[str, Any]) -> str:
    """One record as a line of JSON."""
    return json.dumps(record, ensure_ascii=False) + "\n"


def _cell(value: object) -> str:
    return f"{value:.3f}" if isinstance(value, float) else str(value)
