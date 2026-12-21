# Changelog

## Unreleased

- `radix/simulation/`: iterated learning. A language passes down a chain of learners, each taught half of the previous one's words. `python -m radix chain` runs it with a free baseline learner that never splits endings; `--learner claude --model <model>` uses Claude, prints the expected cost first, and `--estimate` stops there. Each generation reports compositionality, distinct words, endings, accuracy on unseen meanings and transmission error; `--out` keeps every word as JSON lines.
- `radix/morphology/`: invented verb languages for the learning study. A language groups person, number and tense into suffixes: `(person) (number) (tense)` gives `dak-mi-ka-tu`, `(person, number, tense)` gives `dak-li`. `generate_pair(seed)` draws a fresh pair that shares no syllable, and `buildable_from_rest` says whether a held-out cell can be built from the others.
- `game/`: gammo, an ink-comic game you read by decoding. It opens in the cushion castle with a family puzzle in gammo, and draws each letter's moving or still mark under it. A pages workflow publishes it.
- Stage 1 reads reported speech: `قال موسى ضربت سلمى عيسى` compiles to `(say :agent musa :message (hit :agent salma :patient isa))` and runs as `musa said: salma hit isa`. Reports nest, and `قالت` with a masculine speaker is refused.
- `python -m radix run "<sentence>"` compiles a sentence and runs it in node. A prelude built from the lexicon defines every noun and verb, so `ضربت موسى سلمى` prints `salma hit musa`.
- Stage 2 reads nested forms: `(say :agent musa :message (hit :agent salma :patient isa))` compiles to `say({agent: musa, message: hit({agent: salma, patient: isa})});`. A missing or extra `)` is refused by name.
- Stage 2 writes JavaScript: `(hit :agent salma :patient musa)` compiles to `hit({agent: salma, patient: musa});`.
- Stage 2 refuses malformed forms with a `ValueError` that names the problem.
- `compile_sentence` runs both stages, and `python -m radix "<sentence>"` prints both outputs.
- Tests for both stages, including running the output in node, and CI for format, lint and tests on Python 3.10 and 3.13.
- `docs/design.md`: why the stages are split, why roles are keywords, and what is not built yet.
