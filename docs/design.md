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

The parser is rule-based and reads a controlled piece of Arabic: a verb and two nouns from a small lexicon. It is not a general Arabic parser.

Stage 1 is a thin layer over the parser: the parser decides which noun is the subject, weighing case, semantics, agreement and word order in that rank, and stage 1 writes the answer down. A sentence the parser calls ambiguous or ungrammatical does not compile; the compiler stops rather than guess.

Reported speech (قال, a speaker, then a sentence) has one noun and one reading, so the preferences have nothing to rank. The constraints still apply: `read_speaker` runs the same case and agreement checks as any other subject. It once had its own shorter copy of them, and accepted speakers the parser would have refused.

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

Stage 2 refuses anything it cannot write as valid JavaScript, with a `ValueError` that names the problem: no parentheses, a missing or extra `)`, a keyword with no value, a value with no keyword, the same keyword twice, a form where a name belongs, a word that is not a JavaScript identifier (Arabic script included, so stage 1 must transliterate), a reserved word used as a name or a value, or forms more than 100 deep. A reserved word is allowed as a key, because `{class: musa}` is valid.

`radix run` executes the output in node, in a separate process with a time limit. That is not a sandbox. It is safe because the program can only hold calls and names that stage 2 wrote, so `run_javascript` must never be handed JavaScript from anywhere else, and an API should expose `compile`, not `run`.

Rejected: positional arguments, `hit(salma, musa)`. That ties the meaning to the position again, which is the English habit the Arabic does without. With one object argument the roles keep their names, and `hit({patient: musa, agent: salma})` means the same thing.

## The Lisp as a language

`lisp/` reads the forms stage 1 writes, and more: definitions, functions, conditions and arithmetic. It exists to ask the paper's question of a programming language. A case ending marks the word, so the word can move; a role does the same for an argument.

| Step | File | Reads | Writes |
| --- | --- | --- | --- |
| read | `grammar.peggy` | text | the syntax tree in `tree.ts` |
| generate | `generate.ts` | the tree | JavaScript's own tree (ESTree), which escodegen prints |

Everything that can be refused is refused while reading, where the line and the column are still known. The generator has one way to fail, a tree too deep for the stack, and `compile` reports it the same way.

A function takes its arguments by role or by place, never both. `(hit musa :patient salma)` would need a rule for which role the first place fills, and that rule is the word order the roles are there to replace.

Known gap: calling a function by place when it was defined by role compiles, and the program then finds its arguments missing. Catching it needs a pass that knows every definition.

Rejected: replacing stage 2 with this. `radix` would need node and two packages to compile a sentence, and the page in `try/` runs the Python in the browser. The cost is two generators for role forms, so a test compiles real sentences with both and compares.

## The game

A language and an experiment are data, and the code that plays them knows neither. An experiment names words (`write.past`) and a language spells them, so either can be changed alone. `load` checks both files before anything is drawn and lists every problem at once, because the people writing them are not the people who wrote the game.

The page is one component, `Game`, with a thin route around it that reads the address. Nothing under `src/lib` imports from SvelteKit, so the component works in a site on another version of it. That is the way into Fuiz, whose website is SvelteKit too.

Rejected: a server that hands out the experiments. The files are built into the page, so it plays from any static host, and a host that takes it in has nothing to run.

Rejected: sending answers as they are given. A player sees all of them first and then chooses to send them, and a study needs that choice.

## Results server

`api/main.py` stores the experiment's sessions in SQLite. The page and the server share one contract: an id made by the page, and one row per trial. The server checks each row, then the rows together, because four valid rows can still not be a session.

The id makes saving safe to repeat. A page that got no answer can't know whether its results arrived, so it has to be able to send them again. A unique index on (session, trial) refuses the second copy, and the server answers as it did the first time. The same id with different answers is a 409.

Games from `game/` go to their own tables through `/games`, in the same way. The endpoint is off unless the host sets `RADIX_SAVE_GAMES`, because this server is redeployed from `main` and collecting from people needs an approval first, not a merge.

Rejected: checking for the id before inserting. Two copies arriving together would both find nothing and both insert; the index can't be raced.

## Chains that cost money

A Claude chain is a series of paid calls, each depending on the one before. Every generation is written out before the next call. `--resume` reads them back and replays the seed's random draws without asking the learner again, so the finished file is the same one an unbroken run would have made with the same answers. It refuses a file made with other settings.

An answer with a missing, repeated or blank word is not repaired or asked for again: it stops the chain and is kept in `<out>.rejected`. Whatever got through would be taught to every learner after it.

## Not built yet

- Nested sentences in Arabic beyond قال. Stage 1 nests reported speech, but any other sentence is still a verb and two nouns, because the parser reads three words.
- A bigger lexicon. `data/lexicon.json` has a handful of names, foods and verbs, found by spelling.
- Stage 1 on top of `analyzer.py`, so a verb is found by its root and pattern instead of by spelling.
- Sentences longer than a verb and two nouns.
- A rate limit on the results server, and a way to know participants.
