<img src="assets/logo.svg" width="320" alt="radix">
a research toolkit investigating the relationships among language, cognition, and computation, utilizing arabic as a lens

**why radix exists:** [symsys 195w report](docs/symsys195w-report.md) · **play the experiment:** [rhasanein.github.io/radix/experiment](https://rhasanein.github.io/radix/experiment/)

# what's here
- `experiment/`: v0, the shape-matching game from the 195w report
- `radix/`: the compiler (arabic → lisp → javascript)
- `radix/morphology/`: invented verb languages for a study of how word structure shapes learning, in people and in claude
- `game/`: gammo, an ink-comic game you read by decoding a language built on al-khalil's moving and still letters

# research directions
syntax and semantics, linguistically informed data structures, language and cognition

# 1. compiler (v0.1 early)
it compiles a short arabic verbal sentence into runnable javascript in two stages, with a lisp expression in the middle:

## stage1: arabic -> lisp (declension and inflection) 
input: an arabic sentence (verb, noun, noun)
output: a lisp form naming who did what

rules: $
- if the verb ends in the feminine marker (ta/ت), the feminine noun is the agent
- otherwise, the first noun is the agent 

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

قالت needs a feminine speaker, same as ضربت.

# 2. morphology study (started dec 20)
does the shape of a word change how people and ai agents learn a language's rules? learners see some forms of an invented verb and are asked for the ones they never saw.

```
                     agglutinative     fusional
I walk               dak-mi            dak-zo
we walk              dak-mi-ka         dak-ru
I walked             dak-mi-tu         dak-fe
we walked            dak-mi-ka-tu      dak-li
```

a learner of the first can build "we walked" from pieces; a learner of the second can't. `generate_pair(seed)` makes a new pair of languages like these, so the study can run on many of them. the idea of fusion as a held-out-cell test comes from [rathi, hahn and futrell (2021)](https://aclanthology.org/2021.emnlp-main.793/).
