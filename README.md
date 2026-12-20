<img src="assets/logo.svg" width="320" alt="radix">
a research toolkit investigating the relationships among language, cognition, and computation, utilizing arabic as a lens

**why radix exists:** [symsys 195w report](docs/symsys195w-report.md) · **play the experiment:** [rhasanein.github.io/radix/experiment](https://rhasanein.github.io/radix/experiment/)

# what's here
- `experiment/`: v0, the shape-matching game from the 195w report
- `radix/`: the compiler (arabic → lisp → javascript)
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
