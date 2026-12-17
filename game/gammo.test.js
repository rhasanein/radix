// node --test game/*.test.js
//
// Gammo's contract: words scan into moving and still letters the way
// al-Khalil scans them, and only his six shapes are words.

const test = require("node:test");
const assert = require("node:assert/strict");

const { SHAPES, scan, shapes, weight, maria } = require("./gammo.js");

test("the kin words scan as Raghad wrote them", () => {
  // one consonant names the person, -ah makes it kin: a light cord
  for (const word of ["mah", "bah", "qah", "sah"]) {
    assert.equal(scan(word), "/o");
    assert.deepEqual(shapes(scan(word)), ["/o"]);
  }
  // a child is the sibling one shape heavier: a joined peg
  assert.equal(scan("qahii"), "//o");
  assert.equal(scan("sahii"), "//o");
  assert.ok(weight("qahii") > weight("qah"));
});

test("a long vowel is a moving letter, then a held one", () => {
  assert.equal(scan("baab"), "/oo"); // b moves, a is held, b is still
  assert.throws(() => shapes(scan("baab")), /two still letters touch/);
  assert.equal(scan("baaba"), "/o/");
});

test("every one of the six shapes can be spelled", () => {
  const spelled = {
    "/o": "lam",
    "//": "lana",
    "//o": "nawam",
    "/o/": "zafhi",
    "///o": "jabalin", // the tanween n is the still letter, as in جبلٍ
    "////o": "samakatin",
  };
  for (const [shape, word] of Object.entries(spelled)) {
    assert.ok(shape in SHAPES);
    assert.deepEqual(shapes(scan(word)), [shape], word);
  }
});

test("Maria's Mohammed is two light cords", () => {
  assert.equal(scan("hammat"), "/o/o");
  assert.deepEqual(shapes(scan("hammat")), ["/o", "/o"]);
});

test("Maria says d and k as t", () => {
  assert.equal(maria("hammad"), "hammat");
  assert.equal(maria("kitab"), "titab");
  assert.equal(maria("mah"), "mah");
});

test("no vowel stands alone", () => {
  assert.throws(() => scan("ah"), /no vowel stands alone/);
  assert.throws(() => scan("baaab"), /no vowel stands alone/);
  assert.throws(() => scan("bai"), /no vowel stands alone/);
});

test("words outside gammo's sounds are refused", () => {
  assert.throws(() => scan("rah"), /gammo has no "r"/);
});

test("shapes outside the six are refused", () => {
  assert.throws(() => shapes("o/o"), /starts on a moving letter/);
  assert.throws(() => shapes("/////o"), /not one of the six shapes/);
  assert.throws(() => shapes("///"), /not one of the six shapes/);
});
