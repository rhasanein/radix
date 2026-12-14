# Design

## Principle

Compile what the sentence means, not the order it was said in. In ضربت موسى سلمى the agent is سلمى, named last; the ت on the verb says so. The compiler carries that meaning to JavaScript, where it should be just as independent of word order.

## Two stages

```
ضربت موسى سلمى  ->  (hit :agent salma :patient musa)  ->  hit({agent: salma, patient: musa});
     stage 1: roles.py                stage 2: to_javascript.py
```

| Stage | Reads | Writes | Knows about |
| --- | --- | --- | --- |
| 1, `find_roles` | Arabic | a Lisp form | agreement, gender, the lexicon |
| 2, `to_javascript` | a Lisp form | one JavaScript statement | nothing Arabic |

`compile_sentence` runs both, and `python -m radix "<sentence>"` prints both outputs so the middle form stays visible.

The Lisp form is the whole interface between the stages. Stage 2 never sees Arabic, so it can be checked on forms alone. Any later front end, such as one built on `analyzer.py`, only has to write the same forms.

## Stage 2

A form is a name followed by keyword/value pairs. The name becomes the function and the pairs become one object argument, in the order they were written:

```
(hit :agent salma :patient musa)  ->  hit({agent: salma, patient: musa});
```

Values are bare identifiers, not strings. The output is a program about `salma`, not about the text `"salma"`, so whatever runs it defines the people and the verbs. The tests run it in node with the smallest such world: two constants and a `hit` function.

Stage 2 refuses anything it cannot write as valid JavaScript, with a `ValueError` that names the problem: no parentheses, a keyword with no value, a value with no keyword, the same keyword twice, or a word that is not a JavaScript identifier (Arabic script included, so stage 1 must transliterate).

Rejected: positional arguments, `hit(salma, musa)`. That ties the meaning to the position again, which is the English habit the Arabic does without. With one object argument the roles keep their names, and `hit({patient: musa, agent: salma})` means the same thing.

## Not built yet

- Nested forms, such as a sentence inside a sentence. Stage 2 reads one flat form.
- A real lexicon. `data/lexicon.json` is empty, and stage 1 has its own small tables of one verb and two names.
- Stage 1 on top of `analyzer.py`, so a verb is found by its root and pattern instead of by spelling.
- Word orders other than verb, noun, noun.
- A JavaScript runtime that defines the verbs and the people, so the output runs without a prelude written by hand.
- The `api/` server.
