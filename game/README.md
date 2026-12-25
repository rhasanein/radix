# gammo

a story game in the style of an ink comic, read top to bottom. it opens in a castle two children built out of living-room cushions, where they speak gammo. each strip ends in a puzzle: a few words and what they mean, then a new word to read, like a rosetta stone.

```
python3 -m http.server -d game 8000    # then open http://localhost:8000
node --test game/*.test.js             # the language, the puzzles and the route
```

the pages workflow publishes it to [rhasanein.github.io/radix/game](https://rhasanein.github.io/radix/game/).

## gammo

gammo is built on al-khalil's prosody. every letter is moving (it carries a vowel, `/`) or still (it carries nothing, `o`), and a word is made of his six shapes: `/o`, `//`, `//o`, `/o/`, `///o`, `////o`. the game draws each letter's mark under it, so `qahii` reads `/ / o`.

in the castle, time stopped at one moment, so gammo only has the past. a word made one beat heavier is one step further from that moment: qah (sister, `/o`) becomes qahii (daughter, `//o`), one generation down.

## try another language

the game's code knows no language. each one is a file in `languages/`, and each set of puzzles is a file in `experiments/`, so a new experiment is one or two new files and no new code.

```
http://localhost:8000/                                               the story
http://localhost:8000/?experiment=new-forms                          an experiment on invented verb endings
http://localhost:8000/?experiment=new-forms&language=fusional-1      the same questions, in another language
```

`new-forms` is there as an example. its two languages are the ones claude haiku started from in chain 1 of [the iterated learning run](../experiments/iterated-learning/README.md). in `agglutinative-1` the word you haven't seen can be built from pieces you have; in `fusional-1` it can't, so a first try is a guess.

**1. write the language**, `languages/<name>.json`. either list the words, meaning first:

```json
{ "words": { "house": "bayt", "door": "baab" } }
```

or give the rule. digits are slots for the root's letters, in any script, and an ending is a pattern too (`"123-mi"`):

```json
{
  "patterns": { "past": "1a2a3a", "doer": "1aa2i3", "place": "ma12a3a" },
  "roots": {
    "write": { "letters": "ktb", "forms": { "past": "wrote", "doer": "writer", "place": "library" } },
    "study": { "letters": "drs", "forms": { "past": "studied", "doer": "student", "place": "school" } }
  }
}
```

that makes six words, from `write.past` (kataba) to `study.place` (madrasa).

**2. write the experiment**, `experiments/<name>.json`. it names words and never spells them, which is why the language can be swapped:

```json
{
  "title": "my experiment",
  "language": "my-language",
  "answers": true,
  "stops": [
    {
      "name": "first",
      "clues": ["write.past", "write.place"],
      "read": "study.place",
      "others": ["study.past", "study.doer"]
    }
  ]
}
```

- `read` shows a word and offers meanings. `write` shows a meaning and offers words. `others` are the wrong answers.
- a sentence is a list of words with its meaning: `{ "say": ["write.past", "study.doer"], "means": "the student wrote" }`.
- `strip` (up to you) is the comic before a puzzle, using the drawings in `scenes.js`. `{write.past}` in a caption, a speech bubble or a `hint` is spelled out by the language.
- `"answers": true` keeps every try and how long it took, and lets the player download them as a table at the end. nothing is sent. for a study, count the first tries: a wrong answer can be tried again.

**3. check it**, then play it:

```
node game/check.js                          every file
node game/check.js <experiment> <language>  one experiment, on a language you pick
```

it lists what's wrong in words, like `stop 2 (kelo): gammo has no word "speak.past"`.

running one of these with people is research, so ask your ethics board first.

what still needs code: a new drawing (`scenes.js`), a new kind of mark under the letters (`marks.js`), and a new kind of question.

## how it's built

| file | what it holds |
| --- | --- |
| `languages/` | the words: gammo, vel (the stand-in the later relays still speak) and two invented verb languages |
| `experiments/` | the puzzles: `gammo.json` is the story, `new-forms.json` the example |
| `language.js` | reads a language file and makes its words |
| `experiment.js` | reads an experiment file and gets its puzzles ready, as a linked list of stops |
| `game.js` | walks the list, draws each strip, checks answers, saves progress |
| `check.js` | says what's wrong with a file |
| `gammo.js` | the rules of gammo's sound: `marks`, `scan`, `shapes` and the heavier forms |
| `marks.js` | the marks a language can ask for under its letters |
| `scenes.js` | the drawings, one SVG function per scene |

the tests check that every gammo word is made of the six shapes, that each heavier word is exactly one beat heavier, that every puzzle in every file has one right answer, and that the story's languages appear nowhere in `game.js`, `experiment.js` or `language.js`.

no framework and no build step: plain scripts, so it runs from any static host.

## not built yet

- the relays after the castle still speak vel.
- maria's alphabet, where d and k become t (`maria()` is there, no puzzle uses it yet).
- hand-drawn art. the panels are SVG drawn in an ink style.
