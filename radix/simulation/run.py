"""Run a set of chains and keep every generation as one JSON line."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator
from typing import Any

from radix.morphology.generator import generate_languages
from radix.morphology.languages import AGGLUTINATIVE, FUSIONAL, INTERMEDIATE
from radix.simulation.chain import Learner, run_chain
from radix.simulation.meanings import all_meanings, speak
from radix.simulation.metrics import summarize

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


def run_chains(
    starts: list[str],
    learner: Learner,
    chains: int,
    generations: int,
    bottleneck: int,
    seed: int,
    progress: Callable[[str], None] | None = None,
) -> Iterator[dict[str, Any]]:
    """Every generation of every chain, as a flat record.

    Chain i of every start uses seed + i, so the three starting languages in
    a chain share their stems and the random choices of who is taught what.
    They never share a suffix. Records come out a chain at a time, so a long
    run can be saved as it goes; `progress` gets a line per generation.
    """
    for i in range(chains):
        languages = generate_languages(seed + i, {s: STARTS[s] for s in starts})
        for start in starts:
            words = speak(languages[start], seed + i)
            label = f"{start} chain {i}"

            def report(g, label=label):
                if progress:
                    progress(f"{label}: generation {g.number} of {generations}")

            chain = run_chain(words, learner, generations, bottleneck, seed + i, report)
            for generation, row in zip(chain, summarize(chain)):
                yield {
                    "start": start,
                    "chain": i,
                    "seed": seed + i,
                    **row,
                    "seen": sorted(m.describe() for m in generation.seen),
                    "words": {m.describe(): w for m, w in generation.words.items()},
                }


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
