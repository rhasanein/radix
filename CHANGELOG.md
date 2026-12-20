# Changelog

## Unreleased

- `python -m radix run "<sentence>"` compiles a sentence and runs it in node. A prelude built from the lexicon defines every noun and verb, so `ضربت موسى سلمى` prints `salma hit musa`.
- Stage 2 reads nested forms: `(say :agent musa :message (hit :agent salma :patient isa))` compiles to `say({agent: musa, message: hit({agent: salma, patient: isa})});`. A missing or extra `)` is refused by name.
- Stage 2 writes JavaScript: `(hit :agent salma :patient musa)` compiles to `hit({agent: salma, patient: musa});`.
- Stage 2 refuses malformed forms with a `ValueError` that names the problem.
- `compile_sentence` runs both stages, and `python -m radix "<sentence>"` prints both outputs.
- Tests for both stages, including running the output in node, and CI for format, lint and tests on Python 3.10 and 3.13.
- `docs/design.md`: why the stages are split, why roles are keywords, and what is not built yet.
