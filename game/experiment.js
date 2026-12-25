// Reads an experiment file from experiments/ and gets its puzzles ready to
// draw. Like language.js, it knows no language.
//
// A puzzle names words the way the language file does ("write.past") and never
// spells them, so the same experiment can be run on another language that has
// words for the same things.

const words = typeof module !== "undefined"
  ? require("./language.js")
  : { isText, isObject, unknownFields, wordsOf, languageProblems };
const { SCENES: scenes } = typeof module !== "undefined" ? require("./scenes.js") : { SCENES };
const { MARKS: marksByName } = typeof module !== "undefined" ? require("./marks.js") : { MARKS };

const FIELDS = ["title", "title_in_arabic", "intro", "footer", "language", "questions", "answers", "stops", "ending"];
const STOP_FIELDS = ["name", "heading", "language", "strip", "clues", "read", "write", "others", "hint"];
const PANEL_FIELDS = ["scene", "caption", "speech"];

// {} is where the word, or its meaning, goes.
const QUESTIONS = { read: "what does {} mean?", write: "how do you say “{}”?" };

// The names of the words in "{sister}! {brother}!"
function namesIn(text) {
  return [...text.matchAll(/\{([^{}]+)\}/g)].map((match) => match[1]);
}

// The same text with the words spelled out.
function spelled(text, lexicon) {
  return text.replace(/\{([^{}]+)\}/g, (_, name) => lexicon.get(name).say);
}

// A puzzle entry is one word ("write.past"), a few in a row (["write.past",
// "teach.doer"]), or a sentence with its meaning ({ say: [...], means: "..." }).
function parts(entry) {
  if (words.isText(entry)) return { say: [entry] };
  if (Array.isArray(entry)) return { say: entry };
  if (words.isObject(entry)) return { say: [entry.say].flat(), means: entry.means };
  return { say: [] };
}

// One word brings its own meaning; several need one written out.
function phrase(entry, lexicon) {
  const { say, means } = parts(entry);
  const found = say.map((name) => lexicon.get(name));
  return {
    say: found.map((word) => word.say).join(" "),
    means: means ?? (found.length === 1 ? found[0].means : undefined),
  };
}

// The right answer is built from "read" or "write", so it can't be left out
// or misspelled. "read" shows the word and offers meanings; "write" shows the
// meaning and offers words.
function puzzleOf(stop, lexicon) {
  const kind = "read" in stop ? "read" : "write";
  const side = kind === "read" ? "means" : "say";
  const ask = phrase(stop[kind], lexicon);
  return {
    kind,
    ask: kind === "read" ? ask.say : ask.means,
    clues: stop.clues.map((clue) => phrase(clue, lexicon)),
    options: [ask, ...stop.others.map((other) => phrase(other, lexicon))].map((option) => option[side]),
    answer: ask[side],
    hint: spelled(stop.hint ?? "", lexicon),
  };
}

function stripOf(strip, lexicon) {
  return strip.map((panel) => ({
    scene: panel.scene,
    caption: spelled(panel.caption ?? "", lexicon),
    speech: spelled(panel.speech ?? "", lexicon),
  }));
}

function stripProblems(strip, lexicon, language) {
  if (!Array.isArray(strip)) return ["a strip is a list of panels"];
  return strip.flatMap((panel) => {
    if (!words.isObject(panel)) return ["a panel is a { } object"];
    const problems = words.unknownFields(panel, PANEL_FIELDS);
    if (!Object.hasOwn(scenes, panel.scene)) {
      problems.push(`there is no scene "${panel.scene}". the scenes are ${Object.keys(scenes).join(", ")}`);
    }
    for (const name of namesIn(`${panel.caption ?? ""}${panel.speech ?? ""}`)) {
      if (!lexicon.has(name)) problems.push(`${language} has no word "${name}"`);
    }
    return problems;
  });
}

function stopProblems(stop, lexicon, language) {
  const problems = words.unknownFields(stop, STOP_FIELDS);
  if (stop.strip) problems.push(...stripProblems(stop.strip, lexicon, language));
  if ("read" in stop === "write" in stop) {
    return [...problems, 'it needs "read" (show a word, ask its meaning) or "write" (show a meaning, ask for the word), and not both'];
  }
  for (const field of ["clues", "others"]) {
    if (!Array.isArray(stop[field]) || stop[field].length === 0) {
      return [...problems, `"${field}" should be a list with at least one word`];
    }
  }
  const kind = "read" in stop ? "read" : "write";
  const used = [stop[kind], ...stop.clues, ...stop.others].map(parts);
  if (used.some(({ say }) => say.length === 0)) problems.push("a clue or an answer is empty");
  const names = [...used.flatMap(({ say }) => say), ...namesIn(stop.hint ?? "")];
  for (const name of new Set(names)) {
    if (!lexicon.has(name)) problems.push(`${language} has no word "${name}"`);
  }
  if (problems.length) return problems;

  const { clues, ask, options } = puzzleOf(stop, lexicon);
  if (clues.some((clue) => !clue.means) || !ask || options.some((option) => !option)) {
    problems.push('several words in a row need their meaning: { "say": [...], "means": "..." }');
  } else if (new Set(options).size < options.length) {
    problems.push(`two of its answers look the same: ${options.join(", ")}`);
  }
  return problems;
}

// Everything wrong with an experiment, given the languages it uses by name.
function experimentProblems(experiment, languages) {
  const problems = words.unknownFields(experiment, FIELDS);
  if (!words.isText(experiment.title)) problems.push('"title" is missing');
  if ("answers" in experiment && typeof experiment.answers !== "boolean") {
    problems.push('"answers" should be true or false');
  }
  for (const [kind, text] of Object.entries(experiment.questions ?? {})) {
    if (!Object.hasOwn(QUESTIONS, kind)) problems.push(`"questions" can have read and write, not "${kind}"`);
    else if (!words.isText(text) || text.split("{}").length !== 2) {
      problems.push(`the "${kind}" question needs one {} where the word goes`);
    }
  }
  const seen = new Set();
  experiment.stops.forEach((stop, i) => {
    const where = `stop ${i + 1} (${stop.name ?? "no name"})`;
    if (!words.isText(stop.name)) problems.push(`${where}: "name" is missing`);
    else if (seen.has(stop.name)) problems.push(`${where}: another stop has this name`);
    seen.add(stop.name);
    const language = stop.language ?? experiment.language;
    if (!language) problems.push(`${where}: no language, here or at the top of the file`);
    else problems.push(...stopProblems(stop, words.wordsOf(languages[language]), language).map((p) => `${where}: ${p}`));
  });
  if (experiment.ending) {
    const lexicon = words.wordsOf(languages[experiment.language] ?? {});
    problems.push(...stripProblems(experiment.ending, lexicon, experiment.language).map((p) => `ending: ${p}`));
  }
  return [...new Set(problems)];
}

// Thrown when files can't be played; `problems` has one line for each thing to fix.
class CannotPlay extends Error {
  constructor(problems) {
    super(problems.join("\n"));
    this.problems = problems;
  }
}

// Load an experiment and its languages, ready to draw. `read(folder, name)`
// gives back a parsed file: the page fetches it, check.js opens it. `language`
// runs the experiment on another language than the one its file names.
async function load(read, name, language) {
  const experiment = await read("experiments", name);
  if (!words.isObject(experiment) || !Array.isArray(experiment.stops) || !experiment.stops.every(words.isObject)) {
    throw new CannotPlay([`experiments/${name}.json: "stops" should be a list of { } objects`]);
  }
  if (experiment.stops.length === 0) throw new CannotPlay([`experiments/${name}.json: "stops" is empty`]);
  if (language) experiment.language = language;

  const languages = {};
  const problems = [];
  for (const used of new Set([experiment.language, ...experiment.stops.map((stop) => stop.language)])) {
    if (!used) continue;
    languages[used] = await read("languages", used);
    problems.push(...words.languageProblems(languages[used]).map((p) => `languages/${used}.json: ${p}`));
  }
  if (problems.length === 0) {
    problems.push(...experimentProblems(experiment, languages).map((p) => `experiments/${name}.json: ${p}`));
  }
  if (problems.length) throw new CannotPlay(problems);

  return {
    ...experiment,
    questions: { ...QUESTIONS, ...experiment.questions },
    stops: experiment.stops.map((stop) => {
      const used = stop.language ?? experiment.language;
      const lexicon = words.wordsOf(languages[used]);
      return {
        name: stop.name,
        heading: stop.heading ?? stop.name,
        language: used,
        marks: marksByName[languages[used].marks],
        strip: stripOf(stop.strip ?? [], lexicon),
        puzzle: puzzleOf(stop, lexicon),
      };
    }),
    ending: stripOf(experiment.ending ?? [], words.wordsOf(languages[experiment.language] ?? {})),
  };
}

// Link the stops into a list and return its head: each one has a `next`, and
// the player moves one stop at a time.
function chain(stops) {
  return stops.reduceRight((next, stop) => ({ ...stop, next }), null);
}

// Did the player pick the right option?
function check(puzzle, choice) {
  return choice === puzzle.answer;
}

// The options in a random order (Fisher-Yates), so where the answer sits says
// nothing. The puzzle's own list is left as it was.
function shuffled(options, random = Math.random) {
  const copy = [...options];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}

// Rows as a table a spreadsheet, R or pandas can open. Every value is quoted,
// so a comma or a quote in a meaning stays in its cell.
function csv(rows) {
  const cell = (value) => `"${String(value).replaceAll('"', '""')}"`;
  return [Object.keys(rows[0] ?? {}), ...rows.map(Object.values)].map((row) => row.map(cell).join(",")).join("\n");
}

if (typeof module !== "undefined") {
  module.exports = { load, chain, check, shuffled, csv };
}
