# relay

a story game in the style of an ink comic, read top to bottom. alice and bob are planets apart, and every relay between them speaks vel. a relay only passes a message on if alice answers its question in vel, so the player decodes the language one planet at a time, from a few phrases and their meanings, like a rosetta stone.

```
python3 -m http.server -d game 8000    # then open http://localhost:8000
node --test game/*.test.js             # the language, the puzzles and the route
```

## how it's built

| file | what it holds |
| --- | --- |
| `language.js` | vel: roots, patterns, `word(root, pattern)` and `analyze(word)` |
| `planets.js` | the route as a linked list of planets, each with a strip and a puzzle |
| `scenes.js` | the drawings, one SVG function per scene |
| `game.js` | walks the list, draws each strip, checks answers, saves progress |

vel is built like arabic: a root of three consonants carries the meaning (k-l-v, speak) and a pattern places the vowels and sets the kind of word (`1aa2i3`, the one who does it), so k-l-v becomes kalav (spoke), kaaliv (speaker), miklav (radio). every puzzle answer is generated from the language, not typed in by hand, and the tests check that no two roots and patterns spell the same word, so each puzzle has exactly one right answer.

no framework and no build step: plain scripts, so it runs from any static host.

## not built yet

- the real language. vel's roots and words are placeholders.
- two players. for now one player decodes for alice.
- hand-drawn art. the panels are SVG drawn in an ink style.
