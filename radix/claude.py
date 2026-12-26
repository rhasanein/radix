"""What every call to Claude needs: its price, and how to read the answer.

Calls cost money, billed by the Claude API (not a claude.ai plan).
"""

from __future__ import annotations

from typing import Any

# Dollars per million tokens, from Anthropic's price list (December 2026):
# input, output, and input read back from the cache. Thinking tokens are
# billed as output. Haiku costs more than this for a prompt over 100,000 tokens,
# which nothing here comes near.
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50, 0.01),
    "claude-sonnet-5-5": (2.00, 10.00, 0.10),
    "claude-sonnet-5-6": (2.00, 10.00, 0.10),
    "claude-opus-5-5": (4.00, 20.00, 0.20),
    "claude-opus-5-6": (4.00, 20.00, 0.20),
}

# Putting input into the cache costs a quarter more than plain input.
_CACHE_WRITE = 1.25

# Models whose refusals can be retried on another model inside the same call.
_FALLBACK_MODELS = {
    "claude-sonnet-5-5",
    "claude-sonnet-5-6",
    "claude-opus-5-5",
    "claude-opus-5-6",
}


def new_client() -> Any:
    try:
        import anthropic
    except ImportError as e:  # an extra, since most of radix never calls Claude
        raise ValueError(
            'calling Claude needs one more package: pip install -e ".[claude]"'
        ) from e
    client = anthropic.Anthropic()
    if not (client.api_key or client.auth_token or client.credentials):
        raise ValueError(
            "not signed in to the Claude API: run `ant auth login`, or set"
            " ANTHROPIC_API_KEY"
        )
    return client


def fallback_options(model: str) -> dict[str, Any]:
    """What to add to a request so a refusal is retried, where that exists.

    Another model does the retry, so this is for a model doing a job, like the
    director, and never for one being measured: its refusal is a result, and
    another model's answer isn't.
    """
    if model not in _FALLBACK_MODELS:
        return {}
    return {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}


def answered_by(response: Any) -> str:
    """The model whose words these are, which a refusal fallback can change."""
    for step in response.usage.iterations or []:
        if step.type == "fallback_message":
            return step.model
    return response.model


def final_text(content: list[Any]) -> str:
    """The answer, without what a model wrote before it handed over to another."""
    text = ""
    for block in content:
        if block.type == "fallback":
            text = ""
        elif block.type == "text":
            text += block.text
    return text


def api_errors() -> tuple[type[Exception], ...]:
    """What the API client raises, or nothing when it isn't installed."""
    try:
        import anthropic
    except ImportError:
        return ()
    return (anthropic.APIError,)


def check_model(model: str) -> None:
    """Raise ValueError for a model whose cost could not be counted."""
    if model not in PRICES:
        raise ValueError(f"no price for {model}; known: {', '.join(PRICES)}")


def price(model: str, input_tokens: int, output_tokens: int) -> float:
    """Dollars for one call that used no cache."""
    check_model(model)
    per_input, per_output, _ = PRICES[model]
    return (input_tokens * per_input + output_tokens * per_output) / 1_000_000


def price_of(model: str, usage: Any) -> float:
    """Dollars for one call, from the token counts the API reported.

    `input_tokens` leaves out whatever went through the cache, so a long
    conversation looks nearly free unless the cached tokens are added back.
    """
    per_input, _, per_cached = PRICES[model]
    written = usage.cache_creation_input_tokens or 0
    read = usage.cache_read_input_tokens or 0
    cached = (written * per_input * _CACHE_WRITE + read * per_cached) / 1_000_000
    return price(model, usage.input_tokens, usage.output_tokens) + cached
