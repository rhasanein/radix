// Says what is wrong with a language or an experiment before anyone plays it.
//
//     node game/check.js                           every file
//     node game/check.js <experiment>              one experiment
//     node game/check.js <experiment> <language>   the same one, on another language
//
// It loads files with the game's own code, so what passes here can be played.

const fs = require("node:fs");
const path = require("node:path");

const { load } = require("./experiment.js");
const { languageProblems } = require("./language.js");

const names = (folder) => fs.readdirSync(path.join(__dirname, folder)).map((file) => path.basename(file, ".json"));

async function open(folder, name) {
  const file = `${folder}/${name}.json`;
  let text;
  try {
    text = fs.readFileSync(path.join(__dirname, file), "utf8");
  } catch {
    throw new Error(`there is no ${file}`);
  }
  try {
    return JSON.parse(text);
  } catch (error) {
    throw new Error(`${file} is not valid json: ${error.message}`);
  }
}

async function report(what, run) {
  try {
    await run();
    console.log(`ok  ${what}`);
  } catch (error) {
    console.log(error.message);
    process.exitCode = 1;
  }
}

async function main([experiment, language]) {
  if (experiment) {
    const what = `experiments/${experiment}.json${language ? ` in ${language}` : ""}`;
    return report(what, () => load(open, experiment, language));
  }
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

main(process.argv.slice(2));
