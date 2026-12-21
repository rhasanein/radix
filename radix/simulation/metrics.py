"""What changes as a language moves down a chain."""

from __future__ import annotations

from collections import Counter

from radix.simulation.chain import Generation, Words


def compositionality(words: Words) -> float:
    """The share of words that could be rebuilt if their cell were never seen.

    For each word, hide every word with the same cell (all verbs), then ask
    whether its stem and each of its suffixes still turn up somewhere. This is
    the held-out-cell test of Rathi, Hahn and Futrell (2021), as a share
    instead of a surprisal: 1.0 for an agglutinative start, 0.0 for a fusional
    one.

    A word shared by two meanings doesn't count. Otherwise a language that
    collapses into a few words would score as perfectly compositional, since
    its endings turn up everywhere; read this next to `distinct_words`.
    """
    counts = Counter(words.values())
    unique = [m for m in words if counts[words[m]] == 1]
    return sum(_buildable(m, words) for m in unique) / len(words)


def distinct_words(words: Words) -> float:
    """1.0 if every meaning has its own word; lower once words merge."""
    return len(set(words.values())) / len(words)


def endings(words: Words) -> int:
    """How many different endings (everything after the stem) are in use."""
    return len({word.partition("-")[2] for word in words.values()})


def unseen_accuracy(generation: Generation, before: Generation) -> float:
    """How often a learner rebuilt a word it was never taught exactly as it was."""
    unseen = [m for m in generation.words if m not in generation.seen]
    if not unseen:
        return 1.0
    return sum(generation.words[m] == before.words[m] for m in unseen) / len(unseen)


def transmission_error(before: Words, after: Words) -> float:
    """Mean edit distance between a word and its next version, scaled to 0..1."""
    total = sum(
        _distance(before[m], after[m]) / max(len(before[m]), len(after[m]))
        for m in before
    )
    return total / len(before)


def summarize(chain: list[Generation]) -> list[dict[str, float | int]]:
    """One row per generation, ready to print or save."""
    rows = []
    for i, generation in enumerate(chain):
        row: dict[str, float | int] = {
            "generation": generation.number,
            "compositionality": round(compositionality(generation.words), 3),
            "distinct_words": round(distinct_words(generation.words), 3),
            "endings": endings(generation.words),
        }
        if i:
            before = chain[i - 1]
            row["unseen_accuracy"] = round(unseen_accuracy(generation, before), 3)
            row["transmission_error"] = round(
                transmission_error(before.words, generation.words), 3
            )
        rows.append(row)
    return rows


def _buildable(meaning, words: Words) -> bool:
    stem, *suffixes = words[meaning].split("-")
    rest = [(m, w.split("-")) for m, w in words.items() if m.cell != meaning.cell]
    stem_seen = any(m.verb == meaning.verb and p[0] == stem for m, p in rest)
    pieces = {piece for _, p in rest for piece in p[1:]}
    return stem_seen and all(s in pieces for s in suffixes)


def _distance(a: str, b: str) -> int:
    """Levenshtein distance: the fewest insertions, deletions and swaps."""
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        previous, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            previous, row[j] = (
                row[j],
                min(row[j] + 1, row[j - 1] + 1, previous + (x != y)),
            )
    return row[-1]
