"""What a call to Claude costs."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from radix.claude import check_model, price, price_of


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
