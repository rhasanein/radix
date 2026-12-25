import assert from "node:assert/strict";
import { test } from "node:test";
import { parse, stringify } from "smol-toml";
import { names, open } from "../disk.ts";
import { load } from "../src/lib/experiment.ts";
import { toFuiz } from "../src/lib/fuiz.ts";

test("a puzzle becomes a question with its clues in it", async () => {
  const quiz = toFuiz(await load(open, "new-forms", "fusional-1"), () => 0);
  assert.equal(quiz.title, "new forms");
  assert.equal(quiz.slides.length, 4);
  assert.deepEqual(quiz.slides[2].MultipleChoice, {
    title: "ged-be: I slept · ged-mo: you all sleep · how do you say “they sleep”?",
    introduce_question: 15000,
    time_limit: 60000,
    points_awarded: 1000,
    answers: [
      { correct: false, content: { Text: "ged-pu" } },
      { correct: false, content: { Text: "ged-ko" } },
      { correct: false, content: { Text: "ged-vo" } },
      { correct: true, content: { Text: "ged-nu" } },
    ],
  });
});

for (const name of names("experiments")) {
  test(`${name} fits in fuiz, with one right answer each, and survives the file`, async () => {
    const quiz = toFuiz(await load(open, name));
    for (const { MultipleChoice } of quiz.slides) {
      assert.equal(MultipleChoice.answers.filter((a) => a.correct).length, 1);
    }
    // through json, because the parsed objects have no prototype
    assert.deepEqual(JSON.parse(JSON.stringify(parse(stringify(quiz)))), quiz);
  });
}

test("what fuiz has no room for is named, not cut short", async () => {
  const game = await load(open, "new-forms");
  game.stops[0].puzzle.options = [..."abcdefghi"];
  assert.throws(() => toFuiz(game), /new-verb: fuiz takes up to 8 answers, and this has 9/);
  game.stops[0].puzzle.ask = "x".repeat(500);
  assert.throws(() => toFuiz(game), /new-verb: fuiz takes up to 500 letters/);
});
