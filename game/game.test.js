// node --test game/
//
// The game's contract: the language builds and unbuilds words the same
// way, every puzzle can be solved, and the route reaches Bob.

const test = require("node:test");
const assert = require("node:assert/strict");

const { PATTERNS, ROOTS, word, meaning, analyze } = require("./language.js");
const { PLANETS, ENDING, chain, check, shuffled } = require("./planets.js");

test("a word is its root poured into a pattern", () => {
  assert.equal(word("klv", "past"), "kalav");
  assert.equal(word("klv", "doer"), "kaaliv");
  assert.equal(word("klv", "tool"), "miklav");
  assert.equal(word("drm", "mutual"), "tadaaram");
  assert.equal(meaning("drm", "tool"), "ship");
});

test("a root only takes the patterns it lists", () => {
  assert.throws(() => word("svl", "tool"), /svl has no tool form/);
  assert.throws(() => word("xyz", "past"), /unknown root/);
  assert.throws(() => word("klv", "plural"), /unknown pattern/);
});

test("every word the language makes can be pulled apart again", () => {
  // Guards against two (root, pattern) pairs spelling the same word,
  // which would make a puzzle answer ambiguous.
  const seen = new Map();
  for (const [root, forms] of Object.entries(ROOTS)) {
    for (const pattern of Object.keys(forms)) {
      const text = word(root, pattern);
      assert.ok(!seen.has(text), `${text} is both ${seen.get(text)} and ${root}.${pattern}`);
      seen.set(text, `${root}.${pattern}`);
      assert.deepEqual(analyze(text), { root, pattern });
    }
  }
  assert.ok(Object.keys(PATTERNS).length >= 5);
});

test("analyze refuses words the language cannot make", () => {
  assert.equal(analyze("hello"), null);
  assert.equal(analyze("misaval"), null); // svl has no tool form
});

test("the castle speaks gammo, and every word on it is a real gammo word", () => {
  const { WORDS } = require("./gammo.js");
  const castle = PLANETS[0];
  assert.equal(castle.speaks, "gammo");
  for (const clue of castle.puzzle.clues) assert.equal(WORDS[clue.say], clue.means);
  assert.equal(WORDS[castle.puzzle.ask.say], castle.puzzle.answer);
});

for (const planet of PLANETS) {
  test(`the ${planet.name} puzzle has exactly one right answer`, () => {
    const { options, answer } = planet.puzzle;
    assert.equal(new Set(options).size, options.length, "options repeat");
    assert.equal(options.filter((o) => check(planet.puzzle, o)).length, 1);
    assert.ok(options.includes(answer));
    assert.ok(planet.puzzle.hint);
    assert.equal(planet.puzzle.solved, undefined, "the game does not explain the answer");
  });
}

for (const planet of PLANETS) {
  test(`shuffling the ${planet.name} options keeps them, and moves the answer around`, () => {
    const { options, answer } = planet.puzzle;
    const before = [...options];
    const places = new Set();
    for (let i = 0; i < 500; i++) {
      const order = shuffled(options);
      assert.deepEqual([...order].sort(), [...before].sort());
      assert.equal(order.filter((o) => check(planet.puzzle, o)).length, 1);
      places.add(order.indexOf(answer));
    }
    assert.equal(places.size, options.length, "the answer can be anywhere");
    assert.deepEqual(options, before, "the puzzle itself is not changed");
  });
}

test("the route is a linked list that ends at Bob's planet", () => {
  const names = [];
  for (let node = chain(PLANETS); node; node = node.next) names.push(node.name);
  assert.deepEqual(names, PLANETS.map((p) => p.name));
  assert.equal(names.at(-1), "vael");
  assert.equal(chain([]), null);
});

test("every strip is three panels", () => {
  for (const strip of [...PLANETS.map((p) => p.strip), ENDING]) {
    assert.equal(strip.length, 3);
    for (const panel of strip) assert.ok(panel.scene);
  }
});
