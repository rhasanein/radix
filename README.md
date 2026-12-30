<img src="assets/logo.svg" width="320" alt="radix">
a research toolkit investigating the relationships among language, cognition, and computation, occasionally utilizing arabic as a lens

**why radix exists:** [symsys 195w report](docs/symsys195w-report.md) · **try the compiler:** [rhasanein.github.io/radix/try](https://rhasanein.github.io/radix/try/) · **play the experiment:** [rhasanein.github.io/radix/experiment](https://rhasanein.github.io/radix/experiment/) · **play gammo:** [rhasanein.github.io/radix/game](https://rhasanein.github.io/radix/game/)

# what's here
- `experiment/`: v0, the shape-matching game from the 195w report. it asks people which shapes go together
- `api/`: the server that stores the experiment's results, in fastapi and sqlite. it runs on railway
- `radix/`: the compiler (arabic → lisp → javascript), and `analyzer.py`, which takes a word apart into root and pattern
- `lisp/`: that lisp as a small language of its own, compiled to javascript in typescript
- `radix/morphology/`: invented verb languages for a study of how word structure shapes learning, in people and in claude
- `radix/simulation/`: iterated learning, where a language is passed down a chain of learners (claude, or a free baseline)
- `radix/lab/`: asks an ai model who did what in a sentence, and marks it with the compiler. one of its two commands is an agent that picks the sentences itself
- `mcp_server.py`: lets an ai app such as claude use the compiler as a tool, over mcp
- `try/`: a page that runs the compiler in your browser, with a switch for each clue. it collects nothing
- `game/`: gammo, an ink-comic game you read by decoding a language built on al-khalil's moving and still letters. languages and puzzles are files, so [you can add your own](game/README.md#try-another-language) without changing the game. sveltekit and typescript, and it can sit inside [another website](game/README.md#in-another-website). it sends nothing

two of these are studies, and they are separate. the 195w pilot asked six people about shapes, to see whether arabic's root-and-pattern words go with attention to inner texture. iterated learning passes invented languages, agglutinative to fusional, between claude agents. neither one's results say anything about the other's question.

# setup
python 3.10 or newer, and node for `radix run` and the javascript tests.

```
pip install -e .                # the compiler, the parser and the free baseline
pip install -e ".[claude]"      # also claude, as a learner and in the lab
pip install -e ".[api]"         # also the results server
pip install -e ".[mcp]"         # also the mcp server, on python 3.11 or newer
```

to run the tests, with [uv](https://docs.astral.sh/uv/): `uv run pytest`, `node --test experiment/*.test.js` and, in `game/`, `npm install && npm test`.

# research directions
syntax and semantics, linguistically informed data structures, language and cognition

# 1. compiler (v0.1 early)
it compiles a short arabic verbal sentence into runnable javascript in two stages, with a lisp expression in the middle:

## stage1: arabic -> lisp (declension and inflection) 
input: an arabic sentence (verb, noun, noun)
output: a lisp form naming who did what

it reads a small, known vocabulary (16 nouns, 7 verbs and قال), not arabic in general. both nouns are tried as the agent, and each try is judged on four things:
- case: خالدًا is accusative, so it can't be the agent
- agreement: if the verb ends in the feminine marker (ta/ت), a masculine noun can't be the agent
- semantics: bread doesn't eat
- word order: otherwise, the first noun is the agent

breaking case or agreement rules a reading out. if both readings survive, the parser prefers one by semantics first, then agreement (a feminine agent without the ت is allowed in places, just less usual), then word order. `python -m radix parse "أكل الخبز موسى"` shows every verdict.

tests: ضربت موسى سلمى -> (hit :agent salma :patient musa), ضرب موسى سلمى -> (hit :agent musa :patient salma)

## stage2: lisp -> javascript
input: a lisp form
output: a javascript function call

test: (hit :agent salma :patient musa) -> hit({agent: salma, patient: musa});

forms can nest, so a sentence can sit inside a sentence: (say :agent musa :message (hit :agent salma :patient isa)) -> say({agent: musa, message: hit({agent: salma, patient: isa})});

the same form is also a small language, in `lisp/`: see [below](#lisp-as-a-language).

## running it
`python -m radix run` compiles a sentence and runs the javascript in node. the lexicon defines the people and the verbs, so the program says who did what:

```
$ python -m radix run "ضربت موسى سلمى"
salma hit musa
$ python -m radix run "ضرب موسى سلمى"
musa hit salma
```

same three words, and the ت is the only difference.

## reported speech
قال takes a speaker and then a whole sentence, so the arabic can nest too:

```
$ python -m radix compile "قال موسى ضربت سلمى عيسى"
(say :agent musa :message (hit :agent salma :patient isa))
say({agent: musa, message: hit({agent: salma, patient: isa})});
$ python -m radix run "قال موسى قالت سلمى أكل الخبز زيد"
musa said: salma said: zaid ate bread
```

the speaker follows the same rules as any agent: قالت needs a feminine one, قال سلمى is refused, and so is an accusative speaker.

## lisp as a language
in arabic, the endings and the verb say who did what, so the words can move. in most programming languages the place says it: `hit(musa, salma)` and `hit(salma, musa)` are different programs. `lisp/` asks what a language looks like when the words carry their roles instead:

```
(define (hit :agent :patient)
  (+ agent " hit " patient))

(print (hit :agent "Salma" :patient "Musa"))     Salma hit Musa
(print (hit :patient "Musa" :agent "Salma"))     Salma hit Musa
```

names can be in arabic too (`lisp/examples/arabic.lisp`). it has numbers, strings, `define`, `fn`, `if`, `let`, `print`, arithmetic and comparison, and calls by role or by place.

it works in two steps. a [peggy](https://peggyjs.org) grammar (`grammar.peggy`) reads the lisp into a syntax tree, and a recursive generator (`generate.ts`) turns the tree into javascript, printed by [escodegen](https://github.com/estools/escodegen). it needs node 22.18 or newer:

```
cd lisp && npm install
node cli.ts examples/hit.lisp            # the javascript
node cli.ts examples/hit.lisp | node -   # run it
node cli.ts --tree examples/hit.lisp     # the syntax tree
npm test
```

`radix compile` and the `try/` page keep their own second stage in python, so they need nothing installed. a test checks that the two write the same program for the same sentence.

# 2. morphology study
does the shape of a word change how people and ai agents learn a language's rules? learners see some forms of an invented verb and are asked for the ones they never saw.

```
                     agglutinative     fusional
I walk               dak-mi            dak-zo
we walk              dak-mi-ka         dak-ru
I walked             dak-mi-tu         dak-fe
we walked            dak-mi-ka-tu      dak-li
```

a learner of the first can build "we walked" from pieces; a learner of the second can't. `generate_pair(seed)` makes a new pair of languages like these, so the study can run on many of them. the idea of fusion as a held-out-cell test comes from [rathi, hahn and futrell (2021)](https://aclanthology.org/2021.emnlp-main.793/).

## iterated learning
a language passed down a chain: each learner is taught half of the previous learner's words and has to say all 48 (4 verbs × 12 cells). what it can't remember it rebuilds, and the next learner inherits the rebuilt version. the question is which starting structure survives, and what claude turns a fusional language into.

```
python -m radix chain                    # free: a baseline learner that never splits endings
python -m radix chain --learner claude --model claude-haiku-5-5 --chains 5 --estimate
150 calls to claude-haiku-5-5, about $0.17
python -m radix chain --learner claude --model claude-haiku-5-5 --chains 5 --out chains.jsonl
python -m radix chain --learner claude --model claude-haiku-5-5 --chains 5 --out chains.jsonl --resume
```

every generation is saved as soon as it's learned, so a run that stops halfway goes on with `--resume` and pays only for what's left. an existing file is never written over. an answer that skips a meaning, repeats one or gives something that isn't a word stops the chain, and is kept in `chains.jsonl.rejected`.

claude runs need `pip install -e ".[claude]"` and an api key (`ant auth login`, or set `ANTHROPIC_API_KEY`). each generation reports:
- compositionality: share of words that could be rebuilt with their whole cell hidden (words shared by two meanings don't count)
- distinct_words: 1.0 when every meaning has its own word
- unseen_accuracy: how often a learner rebuilt a word it was never taught exactly as it was
- transmission_error: how far words moved from one generation to the next

the baseline wears every start down into a few words; whether claude does better is the experiment. the design follows kirby, cornish and smith (2008) with people and [kouwenhoven et al. (2024)](https://arxiv.org/abs/2412.07646) with llm agents.

# 3. experiment results
the published experiment sends each finished session to the server, and says so once it's stored. if that fails, people can try again or download their answers. on your own computer it saves them to `results.db`:

```
uvicorn api.main:app                          # the server, on port 8000
python -m http.server -d experiment 5500      # then open http://localhost:5500
```

the server takes a whole session or nothing: four trials, each target once, one language. each session has an id, so sending it twice stores it once. the published page finds the server by the address in `experiment/save.js`. the `Dockerfile` builds it for any host that runs containers; mount a volume at `/data`, where the results go. `/health` answers 503 until the volume is there. it can also take games from `game/`, but refuses them unless `RADIX_SAVE_GAMES=yes`. the server has no login and no rate limit, so it needs both before a real study.

# 4. lab
does an ai model use arabic grammar to tell who did what, or does it guess from word order and common sense? the compiler knows the right answer by rule, so it can mark a model's. each sentence is also asked in english, where word order alone gives the answer: a model that misses the english too hasn't shown that the arabic was the hard part.

`ask` puts a fixed list of sentences to a model. `first-noun` is a free stand-in that always says the first noun did it, so it shows what guessing looks like:

```
$ python -m radix ask "ضربت سلمى موسى" "ضربت موسى سلمى" --model first-noun
ضربت سلمى موسى  salma did it: right
Salma hit Musa.  salma did it: right
ضربت موسى سلمى  musa did it: wrong, it was salma
Salma hit Musa.  salma did it: right

decided by  clues       arabic  english
agreement   agree          1/1      1/1
agreement   disagree       0/1      1/1
1 of the 1 arabic mistakes named the first noun
$ python -m radix ask --file sentences.txt --times 4 --model claude-haiku-5-5 --out answers.jsonl
```

the two names are offered both ways round, turn about, so use an even `--times`. a refusal or half an answer is saved with the reason and the run goes on; it isn't counted as right or wrong. if the api can't be reached the run stops, and the same command with `--resume` asks only what is missing. it won't add to a file whose questions were asked another way.

each saved answer also has the exact question, its tokens, and `enough_alone`: every clue that gives the right answer by itself. two spellings of one sentence differ in `input_tokens` only by what the spelling costs.

"disagree" means another clue pointed the wrong way. only those rows can tell reading the grammar from a lucky guess.

`lab` gives a question to an agent, the director, which decides what to ask next from the last answers and then writes a report:

```
python -m radix lab --model claude-haiku-5-5 --budget 0.50 --out lab.jsonl
```

it has three tools: the compiler, the model being tested, and the score. the marking and counting are done in code, and the score is printed under its report, so a number it gets wrong can be seen. it stops testing at the budget or after 15 turns. the report comes on top, and it prints the most that can add before it starts. it picks sentences because of earlier mistakes, so its score is for finding where to look. `ask` with a list written beforehand is the fair measure. the director is claude-opus-5-6 unless you pass `--director`, and that model needs an account that allows 30-day data retention.

first runs, with every answer: `experiments/who-did-what/`. does it matter how the ending is written: `experiments/written-marks/`.

to run the page in `try/` on your own computer: `python -m http.server`, then open http://localhost:8000/try/.

# 5. mcp server
`mcp_server.py` lets an ai app call the compiler. mcp is a standard way for an app to ask a program what tools it has and then use them. there are two:
- `parse_sentence` says who did what in a sentence, and which clue decided
- `known_words` lists the verbs and nouns it can read

to add it to claude code, with [uv](https://docs.astral.sh/uv/), from the root of the repo:

```
claude mcp add radix -- uv run --directory "$PWD" --isolated --python 3.13 --extra mcp python mcp_server.py
claude mcp list
```

the list should say `radix` is connected. then ask claude something like "use radix: who hit whom in ضربت موسى سلمى?". for that sentence the tool answers (shortened):

```
{"doer": "salma", "receiver": "musa", "decided_by": "agreement", "against": ["word_order"], "english": "Salma hit Musa."}
```

a sentence it can't read comes back as an `error` with the reason, so claude can fix it and try again. it doesn't read reported speech (قال). each call is logged to stderr with how long it took, and without the sentence: `parse_sentence: ok, 1.7 ms`.

it runs on your own computer and only the app that started it can call it. nothing in it opens a port or calls an ai model.
