// The game's contract: it plays any language it is given a file for, says
// what is wrong with a file it can't play, and knows no language itself.

import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { names, open } from "../disk.ts";
import { CannotPlay, chain, check, csv, load, shuffled, type ReadFile } from "../src/lib/experiment.ts";
import { languageProblems, pour, wordsOf, type Language } from "../src/lib/language.ts";

// A made-up language and an experiment on it, for a test to break. They are
// `any` because half of these tests break them.
const tiny = (): any => ({
  patterns: { past: "1a2a3a", doer: "1aa2i3", ending: "123-mi" },
  roots: { write: { letters: "ktb", forms: { past: "wrote", doer: "writer", ending: "writes" } } },
  words: { house: "bayt" },
});
const puzzle = (): any => ({
  title: "tiny",
  language: "tiny",
  stops: [{ name: "one", clues: ["write.past"], read: "write.doer", others: ["house", "write.ending"] }],
});
const from =
  (experiments: Record<string, unknown>, languages: Record<string, unknown>): ReadFile =>
  async (folder, name) => structuredClone(folder === "languages" ? languages[name] : experiments[name]);
const play = (experiment: unknown, language = tiny()) => load(from({ it: experiment }, { tiny: language }), "it");

type Change = (experiment: any, language: any) => unknown;

async function problemsWith(change: Change) {
  const [experiment, language] = [puzzle(), tiny()];
  change(experiment, language);
  try {
    await play(experiment, language);
  } catch (error) {
    assert.ok(error instanceof CannotPlay, String(error));
    return error.problems.join("\n");
  }
  return "";
}

test("a word is its root poured into a pattern", () => {
  assert.equal(pour("ktb", "1a2a3a"), "kataba");
  assert.equal(pour("ktb", "ma12uu3"), "maktuub");
  assert.equal(pour("dak", "123-mi"), "dak-mi", "a stem and an ending is a pattern too");
  assert.equal(pour("كتب", "م12و3"), "مكتوب", "in any script");
});

test("a language's words come from its list and from its roots", () => {
  const words = wordsOf(tiny());
  assert.deepEqual(words.get("house"), { say: "bayt", means: "house" });
  assert.deepEqual(words.get("write.doer"), { say: "kaatib", means: "writer" });
  assert.equal(words.size, 4);
});

test("a puzzle gets its spellings and meanings from the language", async () => {
  const { stops } = await play(puzzle());
  assert.deepEqual(stops[0].puzzle, {
    kind: "read",
    ask: "kaatib",
    clues: [{ say: "kataba", means: "wrote" }],
    options: ["writer", "house", "writes"],
    answer: "writer",
    hint: "",
  });
});

test("the same experiment runs on another language, with only its name changed", async () => {
  const other = { words: { house: "domo", "write.past": "skribis", "write.doer": "skribanto", "write.ending": "skribas" } };
  const read = from({ it: puzzle() }, { tiny: tiny(), other });
  const [here, there] = [await load(read, "it"), await load(read, "it", "other")];
  assert.equal(here.stops[0].puzzle.ask, "kaatib");
  assert.equal(there.stops[0].puzzle.ask, "skribanto");
  assert.equal(there.stops[0].language, "other");
});

test("the game's own code has none of the story's languages in it", async () => {
  const known = new Set(["gammo", "vel"]);
  for (const name of ["gammo", "vel"]) {
    for (const { say } of wordsOf((await open("languages", name)) as Language).values()) known.add(say);
  }
  for (const file of ["Stop.svelte", "Puzzle.svelte", "Word.svelte", "experiment.ts", "language.ts"]) {
    const code = readFileSync(new URL(`../src/lib/${file}`, import.meta.url), "utf8");
    const found = code.split(/[^\p{L}-]+/u).filter((word) => known.has(word));
    assert.deepEqual(found, [], file);
  }
});

const broken: [string, Change, RegExp][] = [
  ["a word the language doesn't have", (e) => (e.stops[0].read = "write.place"), /stop 1 \(one\): tiny has no word "write.place"/],
  ["a word it doesn't have, in a hint", (e) => (e.stops[0].hint = "{houses}"), /tiny has no word "houses"/],
  ["two answers that look the same", (e) => (e.stops[0].others = ["house", "house"]), /look the same: writer, house, house/],
  ["a question both ways", (e) => (e.stops[0].write = "house"), /and not both/],
  ["no question", (e) => delete e.stops[0].read, /it needs "read"/],
  ["no clues", (e) => (e.stops[0].clues = []), /"clues" should be a list with at least one word/],
  ["a sentence without its meaning", (e) => (e.stops[0].clues = [["write.past", "house"]]), /several words in a row need their meaning/],
  ["a misspelled field", (e) => (e.stops[0].hnt = "look"), /"hnt" is not a field here/],
  ["a scene nobody drew", (e) => (e.stops[0].strip = [{ scene: "moon" }]), /there is no scene "moon"/],
  ["two stops with one name", (e) => e.stops.push(e.stops[0]), /stop 2 \(one\): another stop has this name/],
  ["no language", (e) => delete e.language, /no language, here or at the top/],
  ["no title", (e) => delete e.title, /"title" is missing/],
  ["a question with nowhere for the word", (e) => (e.questions = { read: "what?" }), /needs one \{\} where the word goes/],
  ["answers that aren't yes or no", (e) => (e.answers = "yes"), /"answers" should be true or false/],
  ["no stops", (e) => (e.stops = []), /"stops" is empty/],
  ["stops that aren't a list", (e) => (e.stops = "one"), /"stops" should be a list/],
  ["a pattern that isn't listed", (_, l) => (l.roots.write.forms.place = "desk"), /languages\/tiny.json: root "write" uses pattern "place"/],
  ["a pattern with too many slots", (_, l) => (l.patterns.past = "1a2a3a4"), /more slots than "write" has letters/],
  ["a word without a meaning", (_, l) => (l.roots.write.forms.past = ""), /write.past needs a meaning/],
  ["marks nobody wrote", (_, l) => (l.marks = "tones"), /"marks" can be khalil, not "tones"/],
  ["a sound its marks don't cover", (_, l) => (l.marks = "khalil"), /no "y"|has no "-"/],
];
for (const [what, change, says] of broken) {
  test(`${what} is named, not played`, async () => assert.match(await problemsWith(change), says));
}

test("an empty language is refused", () => {
  assert.match(languageProblems({ about: "nothing yet" }).join(), /it has no words/);
  assert.match(languageProblems([]).join(), /one \{ \} object/);
});

for (const name of names("experiments")) {
  test(`${name} can be played, and each puzzle has one right answer`, async () => {
    const { stops } = await load(open, name);
    for (const { puzzle } of stops) {
      assert.equal(new Set(puzzle.options).size, puzzle.options.length);
      assert.equal(puzzle.options.filter((option) => check(puzzle, option)).length, 1);
    }
  });
}

for (const name of names("languages")) {
  test(`${name} has nothing wrong with it`, async () => {
    assert.deepEqual(languageProblems(await open("languages", name)), []);
  });
}

test("shuffling the options keeps them, and moves the answer around", () => {
  const options = ["a", "b", "c", "d"];
  const places = new Set();
  for (let i = 0; i < 500; i++) {
    const order = shuffled(options);
    assert.deepEqual([...order].sort(), options);
    places.add(order.indexOf("a"));
  }
  assert.equal(places.size, options.length, "the answer can be anywhere");
  assert.deepEqual(options, ["a", "b", "c", "d"], "the puzzle itself is not changed");
});

test("answers download as a table, with commas and quotes kept in their cell", () => {
  const rows = [{ ask: "nam", chose: "slept, one night", right: true }, { ask: "x", chose: 'the "wait"', right: false }];
  assert.equal(csv(rows), '"ask","chose","right"\n"nam","slept, one night","true"\n"x","the ""wait""","false"');
  assert.equal(csv([]), "");
});

test("the stops are a linked list", () => {
  const seen = [];
  for (let stop = chain([{ name: "a" }, { name: "b" }]); stop; stop = stop.next) seen.push(stop.name);
  assert.deepEqual(seen, ["a", "b"]);
  assert.equal(chain([]), null);
});

// the story

test("vel builds its words from roots and patterns", async () => {
  const vel = wordsOf((await open("languages", "vel")) as Language);
  assert.deepEqual(vel.get("speak.past"), { say: "kalav", means: "spoke" });
  assert.deepEqual(vel.get("speak.doer"), { say: "kaaliv", means: "speaker" });
  assert.deepEqual(vel.get("travel.tool"), { say: "midram", means: "ship" });
  assert.deepEqual(vel.get("travel.mutual"), { say: "tadaaram", means: "traveled toward each other" });
  assert.ok(!vel.has("befriend.tool"), "a root only takes the patterns it lists");
  const spellings = [...vel.values()].map(({ say }) => say);
  assert.equal(new Set(spellings).size, spellings.length, "no two words are spelled the same");
});

test("the story starts at the castle, in gammo, and ends at Bob's planet", async () => {
  const { stops, ending } = await load(open, "gammo");
  assert.deepEqual(stops.map((stop) => stop.name), ["castle", "kelo", "tesk", "ondo", "vael"]);
  assert.deepEqual(stops.map((stop) => stop.language), ["gammo", "vel", "vel", "vel", "vel"]);
  assert.ok(stops[0].marks, "gammo's marks are drawn");
  assert.equal(stops[3].puzzle.answer, "hazan daarim");
  for (const strip of [...stops.map((stop) => stop.strip), ending]) assert.equal(strip.length, 3);
  for (const { puzzle } of stops) assert.ok(puzzle.hint);
});

test("check.ts passes the files that are here, and fails one that can't be played", () => {
  const script = fileURLToPath(new URL("../check.ts", import.meta.url));
  const run = (...args: string[]) => spawnSync(process.execPath, [script, ...args], { encoding: "utf8" });
  const all = run();
  assert.equal(all.status, 0, all.stdout);
  assert.match(all.stdout, /ok {2}languages\/vel.json/);
  const wrong = run("gammo", "gammo");
  assert.equal(wrong.status, 1);
  assert.match(wrong.stdout, /stop 2 \(kelo\): gammo has no word "speak.past"/);
  assert.match(run("nothere").stdout, /there is no experiments\/nothere.json/);
});
