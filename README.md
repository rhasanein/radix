<img src="assets/logo.svg" width="320" alt="radix">
a research toolkit investigating the relationships among language, cognition, and computation, occasionally utilizing arabic as a lens

**why radix exists:** [symsys 195w report](docs/symsys195w-report.md) · **play the experiment:** [rhasanein.github.io/radix/experiment](https://rhasanein.github.io/radix/experiment/) · **play gammo:** [rhasanein.github.io/radix/game](https://rhasanein.github.io/radix/game/)

# what's here
- `experiment/`: v0, the shape-matching game from the 195w report. it asks people which shapes go together
- `api/`: the server that stores the experiment's results. it runs on railway
- `radix/`: the compiler (arabic → lisp → javascript), and `analyzer.py`, which takes a word apart into root and pattern
- `radix/morphology/`: invented verb languages for a study of how word structure shapes learning, in people and in claude
- `radix/simulation/`: iterated learning, where a language is passed down a chain of learners (claude, or a free baseline)
- `game/`: gammo, an ink-comic game you read by decoding a language built on al-khalil's moving and still letters. it's a story, not an experiment, and collects nothing

two of these are studies, and they are separate. the 195w pilot asked six people about shapes, to see whether arabic's root-and-pattern words go with attention to inner texture. iterated learning passes invented languages, agglutinative to fusional, between claude agents. neither one's results say anything about the other's question.

# setup
python 3.10 or newer, and node for `radix run` and the javascript tests.

```
pip install -e .                # the compiler, the parser and the free baseline
pip install -e ".[claude]"      # also claude as a learner
pip install -e ".[api]"         # also the results server
```

to run the tests, with [uv](https://docs.astral.sh/uv/): `uv run pytest` and `node --test game/*.test.js experiment/*.test.js`.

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
the published experiment doesn't save answers right now. that's paused until stanford's irb says whether the study needs its approval, so people can only download their own. on your own computer it saves them to `results.db`:

```
uvicorn api.main:app                          # the server, on port 8000
python -m http.server -d experiment 5500      # then open http://localhost:5500
```

the server takes a whole session or nothing: four trials, each target once, one language. each session has an id, so sending it twice stores it once. the published page finds the server by the address in `experiment/save.js`, which is empty while saving is paused. the `Dockerfile` builds it for any host that runs containers; mount a volume at `/data`, where the results go. `/health` answers 503 until the volume is there. the server has no login and no rate limit, so it needs both before a real study.
