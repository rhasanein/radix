# gammo

a story game in the style of an ink comic, read top to bottom. it opens in a castle two children built out of living-room cushions, where they speak gammo. each strip ends in a puzzle: a few words and what they mean, then a new word to read, like a rosetta stone.

it needs node 22.18 or newer:

```
cd game && npm install
npm run dev      # then open http://localhost:5173
npm test         # the languages, the puzzles and the route
```

the pages workflow publishes it to [rhasanein.github.io/radix/game](https://rhasanein.github.io/radix/game/).

## gammo

gammo is built on al-khalil's prosody. every letter is moving (it carries a vowel, `/`) or still (it carries nothing, `o`), and a word is made of his six shapes: `/o`, `//`, `//o`, `/o/`, `///o`, `////o`. the game draws each letter's mark under it, so `qahii` reads `/ / o`.

in the castle, time stopped at one moment, so gammo only has the past. a word made one beat heavier is one step further from that moment: qah (sister, `/o`) becomes qahii (daughter, `//o`), one generation down.

## try another language

the game's code knows no language. each one is a file in `languages/`, and each set of puzzles is a file in `experiments/`, so a new experiment is one or two new files and no new code.

```
http://localhost:5173/                                               the story
http://localhost:5173/?experiment=new-forms                          an experiment on invented verb endings
http://localhost:5173/?experiment=new-forms&language=fusional-1      the same questions, in another language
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
- `strip` (up to you) is the comic before a puzzle, using the drawings in `src/lib/scenes.ts`. `{write.past}` in a caption, a speech bubble or a `hint` is spelled out by the language.
- `"answers": true` keeps every try and how long it took, and lets the player download them as a table at the end. for a study, count the first tries: a wrong answer can be tried again.

**3. check it**, then play it:

```
node check.ts                          every file
node check.ts <experiment> <language>  one experiment, on a language you pick
```

it lists what's wrong in words, like `stop 2 (kelo): gammo has no word "speak.past"`.

running one of these with people is research, so ask your ethics board first.

what still needs code: a new drawing (`scenes.ts`), a new kind of mark under the letters (`marks.ts`), and a new kind of question.

## saving answers

by default nothing leaves the player's computer. for a study your ethics board has approved, the page can offer a "send your answers" button, and the server in `api/` keeps them in sqlite. both have to be switched on:

```
RADIX_SAVE_GAMES=yes uvicorn api.main:app                     # the server, from the top of the repo
cd game && VITE_SAVE_TO=http://localhost:8000 npm run dev     # the page
```

the published page is built without an address and the hosted server isn't told to save games, so neither does.

## in another website

the game is one svelte component, `Game`, that needs no server and leaves the rest of the page alone. the page here is only an address bar around it. to put it in another sveltekit site, such as [fuiz](https://fuiz.org), run `npm pack` here, add the `.tgz` it makes to that site, and give it a route:

```svelte
<!-- src/routes/radix/+page.svelte -->
<script lang="ts">
  import { Game } from "radix-game";
</script>

<Game />
```

`<Game experiment="new-forms" language="fusional-1" />` plays another one. it was tried in a local copy of the fuiz website (december 2026, svelte 5.56, sveltekit 2.70): their site builds with it, and the whole story plays, on their arabic pages too. it isn't on their website. its letters come from google fonts, which only our own page loads; elsewhere it uses the site's fonts unless you load Lalezar, Aref Ruqaa and Baloo Bhaijaan 2.

## as a live quiz

`to-fuiz.ts` writes an experiment's puzzles as a quiz file. on fuiz, upload it on the create page and host it for a room:

```
node to-fuiz.ts new-forms fusional-1 > new-forms.toml
```

each puzzle is one multiple choice question with its clues in it, 15 seconds to read and 60 to answer. the comic and the hints don't go along.

## how it's built

sveltekit and typescript, built to plain files that any static host can serve from any folder.

| file | what it holds |
| --- | --- |
| `languages/` | the words: gammo, vel (the stand-in the later relays still speak) and two invented verb languages |
| `experiments/` | the puzzles: `gammo.json` is the story, `new-forms.json` the example |
| `src/lib/language.ts` | reads a language file and makes its words |
| `src/lib/experiment.ts` | reads an experiment file and gets its puzzles ready, as a linked list of stops |
| `src/lib/Game.svelte` | loads an experiment and draws the page around it |
| `src/lib/Stop.svelte` | draws one stop and, once it's solved, the next one in the list |
| `src/lib/Strip.svelte`, `Puzzle.svelte`, `Word.svelte`, `Answers.svelte` | the comic, the question, a word with its marks, and the end |
| `src/lib/progress.svelte.ts` | how far the player is, saved in the browser |
| `src/lib/send.ts` | sends the answers to a results server, if there is one |
| `src/lib/fuiz.ts` | an experiment as a fuiz quiz |
| `src/lib/gammo.ts` | the rules of gammo's sound: `marks`, `scan`, `shapes` and the heavier forms |
| `src/lib/marks.ts` | the marks a language can ask for under its letters |
| `src/lib/scenes.ts` | the drawings, one SVG function per scene |
| `check.ts`, `to-fuiz.ts` | the commands |

the tests check that every gammo word is made of the six shapes, that each heavier word is exactly one beat heavier, that every puzzle in every file has one right answer, and that the story's languages appear nowhere in the code that plays them. `npm run check` checks the types. clicking through the page isn't tested in ci yet.

## not built yet

- the relays after the castle still speak vel.
- maria's alphabet, where d and k become t (`maria()` is there, no puzzle uses it yet).
- hand-drawn art. the panels are SVG drawn in an ink style.
