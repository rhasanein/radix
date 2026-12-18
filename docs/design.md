# Design

## Principle

Compile what the sentence means, not the order it was said in. In ضربت موسى سلمى the agent is سلمى, named last; the ت on the verb says so. The compiler carries that meaning to JavaScript, where it should be just as independent of word order.

## Two stages

```
ضربت موسى سلمى  ->  (hit :agent salma :patient musa)  ->  hit({agent: salma, patient: musa});
     stage 1: to_lisp.py               stage 2: to_javascript.py
```

| Stage | Reads | Writes | Knows about |
| --- | --- | --- | --- |
| 1, `to_lisp` | Arabic | a Lisp form | the parser in `radix/syntax` and its lexicon |
| 2, `to_javascript` | a Lisp form | one JavaScript statement | nothing Arabic |

`compile_sentence` runs both, and `python -m radix compile "<sentence>"` prints both outputs so the middle form stays visible.

Stage 1 is a thin layer over the parser: the parser decides which noun is the subject, weighing case, semantics, agreement and word order in that rank, and stage 1 writes the answer down. A sentence the parser calls ambiguous or ungrammatical does not compile; the compiler stops rather than guess.

The Lisp form is the whole interface between the stages. Stage 2 never sees Arabic, so it can be checked on forms alone. Any later front end, such as one built on `analyzer.py`, only has to write the same forms.

## Stage 2

A form is a name followed by keyword/value pairs. The name becomes the function and the pairs become one object argument, in the order they were written:

```
(hit :agent salma :patient musa)  ->  hit({agent: salma, patient: musa});
```

A value is a word or another form, so a sentence can sit inside a sentence. The inner form becomes a call inside the outer argument, and JavaScript runs it first:

```
(say :agent musa :message (hit :agent salma :patient isa))
->  say({agent: musa, message: hit({agent: salma, patient: isa})});
```

Stage 2 works in two passes. `read` splits the text into parentheses and words and builds a tree of `Form`s recursively, one call per `(`. `emit` walks the tree and writes each form as a call. Keeping them apart means the tree can be checked on its own, and a later pass (a type check, say) can sit between them.

Values are bare identifiers, not strings. The output is a program about `salma`, not about the text `"salma"`, so whatever runs it defines the people and the verbs. The tests run it in node with the smallest such world: two constants and a `hit` function.

Stage 2 refuses anything it cannot write as valid JavaScript, with a `ValueError` that names the problem: no parentheses, a missing or extra `)`, a keyword with no value, a value with no keyword, the same keyword twice, a form where a name belongs, or a word that is not a JavaScript identifier (Arabic script included, so stage 1 must transliterate).

Rejected: positional arguments, `hit(salma, musa)`. That ties the meaning to the position again, which is the English habit the Arabic does without. With one object argument the roles keep their names, and `hit({patient: musa, agent: salma})` means the same thing.

## Not built yet

- Nested sentences in Arabic. Stage 2 compiles nested forms, but stage 1 only writes flat ones, because the parser reads three words.
- A bigger lexicon. `data/lexicon.json` has a handful of names, foods and verbs, found by spelling.
- Stage 1 on top of `analyzer.py`, so a verb is found by its root and pattern instead of by spelling.
- Sentences longer than a verb and two nouns.
- A JavaScript runtime that defines the verbs and the people, so the output runs without a prelude written by hand.
- The `api/` server.
