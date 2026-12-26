"""What a call to Claude costs, and whose words come back."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from radix.claude import (
    answered_by,
    check_model,
    fallback_options,
    final_text,
    price,
    price_of,
)


def test_a_call_is_priced_by_its_tokens():
    assert price("claude-haiku-5-5", 1_000_000, 1_000_000) == pytest.approx(0.60)


def test_cached_tokens_are_counted_too():
    usage = SimpleNamespace(
        input_tokens=0,
        output_tokens=0,
        cache_creation_input_tokens=1_000_000,
        cache_read_input_tokens=1_000_000,
    )
    assert price_of("claude-opus-5-6", usage) == pytest.approx(5.00 + 0.20)


def test_a_model_without_a_price_is_refused():
    with pytest.raises(ValueError, match="no price for claude-9"):
        check_model("claude-9")


def test_only_some_models_can_hand_over_a_refusal():
    assert fallback_options("claude-haiku-5-5") == {}
    assert fallback_options("claude-opus-5-6")["fallbacks"] == "default"


def test_words_from_a_second_model_are_known_to_be_its_own():
    # The first model declined partway: its half answer is dropped.
    half = SimpleNamespace(type="text", text='{"words": [')
    whole = SimpleNamespace(type="text", text="done")
    steps = [
        SimpleNamespace(type="message", model="claude-opus-5-5"),
        SimpleNamespace(type="fallback_message", model="claude-sonnet-5-5"),
    ]
    response = SimpleNamespace(
        model="claude-opus-5-5", usage=SimpleNamespace(iterations=steps)
    )
    assert answered_by(response) == "claude-sonnet-5-5"
    assert final_text([half, SimpleNamespace(type="fallback"), whole]) == "done"
