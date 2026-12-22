"""What changes as a language moves down a chain.

A hyphen is spelling, not sound: dak-mi and dakmi are the same word. Every
metric that compares words ignores hyphens. Only `compositionality` and
`endings` read them, because they ask what a word's pieces are.
"""

from __future__ import annotations

from collections import Counter
from itertools import combinations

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
    counts = Counter(_bare(word) for word in words.values())
    unique = [m for m in words if counts[_bare(words[m])] == 1]
    return sum(_buildable(m, words) for m in unique) / len(words)


def topographic_similarity(words: Words) -> float:
    """How well distances between meanings predict distances between words.

    For every pair of meanings, count the features they differ in (verb,
    person, number, tense) and the edits between their words, then take the
    rank correlation of the two. Unlike `compositionality`, this needs no
    hyphens: a language that marks tense by its vowel (bu/be, mu/me) scores
    high even when each ending is a single piece. Near 1 means similar
    meanings get similar words.
    """
    meaning_gaps, word_gaps = [], []
    for (m1, w1), (m2, w2) in combinations(words.items(), 2):
        meaning_gaps.append(
            (m1.verb != m2.verb) + sum(a != b for a, b in zip(m1.cell, m2.cell))
        )
        word_gaps.append(_distance(_bare(w1), _bare(w2)))
    return _correlation(_ranks(meaning_gaps), _ranks(word_gaps))


def distinct_words(words: Words) -> float:
    """1.0 if every meaning has its own word; lower once words merge."""
    return len({_bare(word) for word in words.values()}) / len(words)


def endings(words: Words) -> int:
    """How many different endings (everything after the stem) are in use."""
    return len({word.partition("-")[2] for word in words.values()})


def unseen_accuracy(generation: Generation, before: Generation) -> float:
    """How often a learner rebuilt a word it was never taught exactly as it was."""
    unseen = [m for m in generation.words if m not in generation.seen]
    if not unseen:
        return 1.0
    same = sum(_bare(generation.words[m]) == _bare(before.words[m]) for m in unseen)
    return same / len(unseen)


def transmission_error(before: Words, after: Words) -> float:
    """Mean edit distance between a word and its next version, scaled to 0..1."""
    total = 0.0
    for m in before:
        a, b = _bare(before[m]), _bare(after[m])
        total += _distance(a, b) / max(len(a), len(b), 1)
    return total / len(before)


def measure(
    generation: Generation, before: Generation | None = None
) -> dict[str, float | int]:
    """Every metric for one generation. The last two compare it with `before`,
    the generation that taught it, so generation zero has neither."""
    row: dict[str, float | int] = {
        "generation": generation.number,
        "compositionality": round(compositionality(generation.words), 3),
        "topsim": round(topographic_similarity(generation.words), 3),
        "distinct_words": round(distinct_words(generation.words), 3),
        "endings": endings(generation.words),
    }
    if before:
        row["unseen_accuracy"] = round(unseen_accuracy(generation, before), 3)
        row["transmission_error"] = round(
            transmission_error(before.words, generation.words), 3
        )
    return row


def summarize(chain: list[Generation]) -> list[dict[str, float | int]]:
    """One row per generation of a finished chain."""
    return [measure(g, before) for before, g in zip([None, *chain], chain)]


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


def _bare(word: str) -> str:
    return word.replace("-", "")


def _ranks(values: list[int]) -> list[float]:
    """Ranks from 0, ties sharing their average rank (as in Spearman's rho)."""
    order = sorted(range(len(values)), key=values.__getitem__)
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2
        i = j + 1
    return ranks


def _correlation(xs: list[float], ys: list[float]) -> float:
    """Pearson correlation; 0.0 when either side never varies."""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sx = sum((x - mx) ** 2 for x in xs) ** 0.5
    sy = sum((y - my) ** 2 for y in ys) ** 0.5
    return sxy / (sx * sy) if sx and sy else 0.0
