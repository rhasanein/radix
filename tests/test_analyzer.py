"""Roots and patterns: taking a word apart, with the data the package ships."""

from __future__ import annotations

import json

import pytest

from radix.analyzer import analyze, load_roots
from radix.arabic import normalize
from radix.syntax.lexicon import default_lexicon


@pytest.mark.parametrize(
    ("word", "pattern", "root"),
    [
        ("كتب", "C1C2C3", "كتب"),
        ("كاتب", "C1اC2C3", "كتب"),
        ("كتاب", "C1C2اC3", "كتب"),
        ("مكتب", "مC1C2C3", "كتب"),
        ("مكتبة", "مC1C2C3ة", "كتب"),
        ("مكتوب", "مC1C2وC3", "كتب"),
        ("مَكْتُوبٌ", "مC1C2وC3", "كتب"),
        ("مشروب", "مC1C2وC3", "شرب"),
        ("مأكول", "مC1C2وC3", "اكل"),
    ],
)
def test_a_word_is_a_root_in_a_pattern(word, pattern, root):
    found = {"pattern": pattern, "root": root, "root_in_lexicon": True}
    assert analyze(word, require_root=True) == [found]


def test_every_verb_the_parser_knows_has_a_known_root():
    for verb in default_lexicon().verbs:
        assert analyze(verb.word, require_root=True), verb.word


def test_an_unknown_root_is_reported_or_dropped():
    # درس fits the pattern, but is not one of the roots
    assert analyze("مدروس")[0]["root_in_lexicon"] is False
    assert analyze("مدروس", require_root=True) == []


def test_a_word_no_pattern_fits_has_no_analysis():
    assert analyze("استكتاب") == []
    assert analyze("") == []
    assert analyze("كتب كتب") == []


def test_the_shipped_roots_are_spelled_once():
    roots = [normalize(root) for root in load_roots()["roots"]]
    assert len(set(roots)) == len(roots)


@pytest.mark.parametrize(
    ("data", "problem"),
    [
        ({"nouns": [], "verbs": []}, "has no roots"),
        ({"roots": ["كتب"], "patterns": []}, "has no patterns"),
        ({"roots": ["كتاب"], "patterns": ["C1C2C3"]}, "not a root of three"),
        ({"roots": ["كتب"], "patterns": ["C1اC2"]}, "does not use C1, C2 and C3"),
    ],
)
def test_a_file_that_would_find_nothing_is_refused(tmp_path, data, problem):
    path = tmp_path / "roots.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match=problem):
        load_roots(path)
