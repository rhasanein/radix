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

## how it's built

| file | what it holds |
| --- | --- |
| `gammo.js` | gammo's sounds, `marks`, `scan` and `shapes`, the words so far and their heavier forms |
| `language.js` | vel, the stand-in language the later relays still speak |
| `planets.js` | the route as a linked list: the castle first, then the relays, each with a strip and a puzzle |
| `scenes.js` | the drawings, one SVG function per scene |
| `game.js` | walks the list, draws each strip, checks answers, saves progress |

the tests check that every gammo word is made of the six shapes, that each heavier word is exactly one beat heavier, and that every puzzle has one right answer.

no framework and no build step: plain scripts, so it runs from any static host.

## not built yet

- the relays after the castle still speak vel.
- maria's alphabet, where d and k become t (`maria()` is there, no puzzle uses it yet).
- hand-drawn art. the panels are SVG drawn in an ink style.
