// Says what is wrong with a language or an experiment before anyone plays it.
//
//     node game/check.ts                           every file
//     node game/check.ts <experiment>              one experiment
//     node game/check.ts <experiment> <language>   the same one, on another language
//
// It loads files with the game's own code, so what passes here can be played.

import { names, open } from "./disk.ts";
import { load } from "./src/lib/experiment.ts";
import { languageProblems } from "./src/lib/language.ts";

async function report(what: string, run: () => Promise<unknown>) {
  try {
    await run();
    console.log(`ok  ${what}`);
  } catch (error) {
    console.log((error as Error).message);
    process.exitCode = 1;
  }
}

const [experiment, language] = process.argv.slice(2);
if (experiment) {
  const what = `experiments/${experiment}.json${language ? ` in ${language}` : ""}`;
  await report(what, () => load(open, experiment, language));
} else {
  for (const name of names("languages")) {
    await report(`languages/${name}.json`, async () => {
      const problems = languageProblems(await open("languages", name));
      if (problems.length) throw new Error(problems.map((p) => `languages/${name}.json: ${p}`).join("\n"));
    });
  }
  for (const name of names("experiments")) {
    await report(`experiments/${name}.json`, () => load(open, name));
  }
}
