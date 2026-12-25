// Gammo's contract: words scan into moving and still letters the way
// al-Khalil scans them, and only his six shapes are words.

import assert from "node:assert/strict";
import { test } from "node:test";
import { open } from "../disk.ts";
import { HEAVIER, heavier, maria, marks, scan, SHAPES, shapes, weight } from "../src/lib/gammo.ts";
import type { Language } from "../src/lib/language.ts";

const { words: LEXICON = {} } = (await open("languages", "gammo")) as Language;
const WORDS = Object.values(LEXICON);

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

test("anything but beats is refused, not skipped over", () => {
  for (const bad of ["//oBAD", "BAD//o", "/x/o", "// o", "//o\n", ""]) {
    assert.throws(() => shapes(bad), /beats are written with \/ and o/, JSON.stringify(bad));
  }
});

test("every word in the lexicon is made of the six shapes", () => {
  for (const word of WORDS) {
    assert.ok(shapes(scan(word)).length > 0, word);
  }
});

test("a heavier word is one beat further from the moment", () => {
  for (const [light, heavy] of Object.entries(HEAVIER)) {
    assert.ok(WORDS.includes(light) && WORDS.includes(heavy), `${light} and ${heavy} need meanings`);
    assert.equal(weight(heavy), weight(light) + 1, `${light} -> ${heavy}`);
    assert.equal(heavy[0], light[0], "the word keeps its first consonant");
  }
  assert.equal(heavier("qah"), "qahii");
  assert.equal(heavier("nam"), "nawam");
  assert.throws(() => heavier("mah"), /mah has no heavier form/);
});

test("each letter carries its own mark", () => {
  assert.deepEqual(marks("qahii"), ["/", "", "/", "", "o"]);
  assert.deepEqual(marks("hammat"), ["/", "", "o", "/", "", "o"]);
  for (const word of WORDS) assert.equal(marks(word).length, word.length);
});
