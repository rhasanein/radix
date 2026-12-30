# Changelog

## Unreleased

- `mcp_server.py`: an MCP server, so Claude Code and other AI apps can use the compiler as a tool. `parse_sentence` says who did what and `known_words` lists what it can read. Each call's time is logged to stderr, without the sentence. It needs Python 3.11 and `.[mcp]`.
- `python -m radix ask`: a question that gets no answer is saved with the reason and the run goes on. `--resume` finishes a run that stopped. The two names are offered both ways round; they used to be alphabetical, so older files can be read but not added to. Answers also keep the question, its tokens and every clue that is enough alone.
- A model being tested, in `ask`, `lab` or a chain, no longer hands a refusal to another model. The director still can.
- `python -m radix lab`: a report needs at least one question behind it, one cut short is asked for again, and the most a run can spend past its budget is printed first. A bug in the lab stops the run instead of going to the director.
- `game/` is a SvelteKit app in TypeScript, with the same story and the same look. It is one component, `Game`, that other Svelte sites can use, and it needs `npm install` to run.
- `node game/to-fuiz.ts <experiment>` writes an experiment as a quiz file for Fuiz.
- `api/`: `POST /games` stores a finished game in SQLite, once however often it is sent. It refuses every game unless `RADIX_SAVE_GAMES` is `yes`, and the page only offers to send when it is built with `VITE_SAVE_TO`.
- `game/`: every language and every set of puzzles is a JSON file, and `?experiment=` and `?language=` pick them, so a new experiment needs no new code. `node game/check.ts` says what is wrong with a file. An experiment can keep its answers for the player to download. `new-forms` is an example, on the two languages chain 1 of the first iterated learning run began with. Progress saved in the older game starts over.
- `lisp/`: the Lisp between the two stages is a small language of its own, with functions that take their arguments by role. A Peggy grammar reads it into a syntax tree and a recursive generator writes JavaScript through escodegen. Names can be in Arabic.
- `python -m radix lab`: an agent, the director, investigates whether a model reads Arabic grammar or guesses. It picks the sentences, asks the model, and writes a report. It stops testing at `--budget` dollars or `--turns` turns. The score under the report is counted in code.
- `python -m radix ask`: puts a fixed list of sentences to a model, in Arabic and in English, and marks the answers with the compiler. `--model first-noun` is free. `--out` keeps every answer with the model, its effort and the commit.
- `try/`: a page that runs the compiler in the browser, with a switch for each of the four clues.
- Claude Opus 5.6 and Sonnet 5.6 can be used, in chains too.
- The published experiment sends its results to a hosted server.
- `pip install -e ".[claude]"` works; it failed because the package folder was never named. `.[api]` installs the results server.
- `experiment/`: the page says "saved" only when the server does, offers to try again, and no longer posts to localhost from the published site.
- `api/`: takes only a whole, possible session, and stores it once however often it is sent. **The request changed** from a list of rows to `{id, rows}`.
- `python -m radix chain`: settings are checked before anything is written, an existing `--out` is never written over, each generation is saved as it is learned, and `--resume` goes on with a run that stopped. Lines also record the commit, the model that answered and the tokens.
- Claude's answers are checked before they are taught onward; a bad one stops the chain and is kept in `<out>.rejected`.
- `distinct_words` and `compositionality` treat `dak-mi` and `dakmi` as one word, as the other metrics did.
- Reported speech holds its speaker to the parser's case and agreement rules: `قال سلمى` and `قال خالدًا` are refused.
- Stage 2 refuses reserved words as names, and forms more than 100 deep.
- `analyzer.py` has its own `roots.json`, so `analyze("مكتوب")` finds كتب without being given a lexicon.
- `game/`: options are shuffled (the answer was always first), `shapes` refuses anything but beats, and the game plays without browser storage.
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
