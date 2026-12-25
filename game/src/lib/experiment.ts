// Reads an experiment file from experiments/ and gets its puzzles ready to
// draw. Like language.ts, it knows no language.
//
// A puzzle names words the way the language file does ("write.past") and never
// spells them, so the same experiment can be run on another language that has
// words for the same things.

import {
  isObject,
  isText,
  languageProblems,
  unknownFields,
  wordsOf,
  type Language,
  type Lexicon,
  type Word,
} from "./language.ts";
import { MARKS, type MarksOf } from "./marks.ts";
import { SCENES } from "./scenes.ts";

/** "read" shows a word and asks its meaning; "write" shows a meaning and asks for the word. */
export type Kind = "read" | "write";

/** A panel of the comic before a puzzle. */
export type Panel = { scene: string; caption: string; speech: string };

/** A puzzle entry in a file: a word's name, a few in a row, or a sentence with its meaning. */
type Entry = string | string[] | { say: string | string[]; means: string };

type StopFile = {
  name: string;
  heading?: string;
  language?: string;
  strip?: (Partial<Panel> & { scene: string })[];
  clues: Entry[];
  read?: Entry;
  write?: Entry;
  others: Entry[];
  hint?: string;
};

/** A file in experiments/. */
export type ExperimentFile = {
  title: string;
  title_in_arabic?: string;
  intro?: string;
  footer?: string;
  language?: string;
  questions?: Partial<Record<Kind, string>>;
  answers?: boolean;
  stops: StopFile[];
  ending?: StopFile["strip"];
};

export type Puzzle = {
  kind: Kind;
  ask: string;
  clues: Word[];
  options: string[];
  answer: string;
  hint: string;
};

export type Stop = {
  name: string;
  heading: string;
  language: string;
  marks?: MarksOf;
  strip: Panel[];
  puzzle: Puzzle;
};

/** An experiment ready to draw: every word spelled out. */
export type Experiment = Pick<
  ExperimentFile,
  "title" | "title_in_arabic" | "intro" | "footer" | "answers"
> & {
  questions: Record<Kind, string>;
  stops: Stop[];
  ending: Panel[];
};

export type Folder = "experiments" | "languages";

/** Gives back a parsed file: the page has them built in, check.ts opens them. */
export type ReadFile = (folder: Folder, name: string) => Promise<unknown>;

/** The parsed file, or an error that says which one is broken. */
export function parse(file: string, text: string): unknown {
  try {
    return JSON.parse(text);
  } catch (error) {
    throw new Error(`${file} is not valid json: ${(error as Error).message}`);
  }
}

const FIELDS = ["title", "title_in_arabic", "intro", "footer", "language", "questions", "answers", "stops", "ending"];
const STOP_FIELDS = ["name", "heading", "language", "strip", "clues", "read", "write", "others", "hint"];
const PANEL_FIELDS = ["scene", "caption", "speech"];

// {} is where the word, or its meaning, goes.
const QUESTIONS: Record<Kind, string> = { read: "what does {} mean?", write: "how do you say “{}”?" };

// The names of the words in "{sister}! {brother}!"
function namesIn(text: string): string[] {
  return [...text.matchAll(/\{([^{}]+)\}/g)].map((match) => match[1]);
}

// Only called once the problems below are ruled out, so every name is there.
function wordFor(name: string, lexicon: Lexicon): Word {
  const word = lexicon.get(name);
  if (!word) throw new Error(`no word "${name}"`);
  return word;
}

// The same text with the words spelled out.
function spelled(text: string, lexicon: Lexicon): string {
  return text.replace(/\{([^{}]+)\}/g, (_, name) => wordFor(name, lexicon).say);
}

// The words an entry names, and its meaning if it is written out.
function parts(entry: unknown): { say: string[]; means?: string } {
  if (isText(entry)) return { say: [entry] };
  if (Array.isArray(entry)) return { say: entry };
  if (isObject(entry)) return { say: [entry.say].flat() as string[], means: entry.means as string };
  return { say: [] };
}

// One word brings its own meaning; several need one written out.
function phrase(entry: unknown, lexicon: Lexicon): { say: string; means?: string } {
  const { say, means } = parts(entry);
  const found = say.map((name) => wordFor(name, lexicon));
  return {
    say: found.map((word) => word.say).join(" "),
    means: means ?? (found.length === 1 ? found[0].means : undefined),
  };
}

const kindOf = (stop: object): Kind => ("read" in stop ? "read" : "write");

// The right answer is built from "read" or "write", so it can't be left out
// or misspelled. "read" shows the word and offers meanings; "write" shows the
// meaning and offers words.
function puzzleOf(stop: StopFile, lexicon: Lexicon): Puzzle {
  const kind = kindOf(stop);
  const side = kind === "read" ? "means" : "say";
  const ask = phrase(stop[kind], lexicon) as Word;
  const others = stop.others.map((other) => phrase(other, lexicon) as Word);
  return {
    kind,
    ask: kind === "read" ? ask.say : ask.means,
    clues: stop.clues.map((clue) => phrase(clue, lexicon) as Word),
    options: [ask, ...others].map((option) => option[side]),
    answer: ask[side],
    hint: spelled(stop.hint ?? "", lexicon),
  };
}

function stripOf(strip: StopFile["strip"] = [], lexicon: Lexicon): Panel[] {
  return strip.map((panel) => ({
    scene: panel.scene,
    caption: spelled(panel.caption ?? "", lexicon),
    speech: spelled(panel.speech ?? "", lexicon),
  }));
}

function stripProblems(strip: unknown, lexicon: Lexicon, language?: string): string[] {
  if (!Array.isArray(strip)) return ["a strip is a list of panels"];
  return strip.flatMap((panel) => {
    if (!isObject(panel)) return ["a panel is a { } object"];
    const problems = unknownFields(panel, PANEL_FIELDS);
    if (!Object.hasOwn(SCENES, String(panel.scene))) {
      problems.push(`there is no scene "${panel.scene}". the scenes are ${Object.keys(SCENES).join(", ")}`);
    }
    for (const name of namesIn(`${panel.caption ?? ""}${panel.speech ?? ""}`)) {
      if (!lexicon.has(name)) problems.push(`${language} has no word "${name}"`);
    }
    return problems;
  });
}

function stopProblems(stop: StopFile, lexicon: Lexicon, language: string): string[] {
  const problems = unknownFields(stop, STOP_FIELDS);
  if (stop.strip) problems.push(...stripProblems(stop.strip, lexicon, language));
  if ("read" in stop === "write" in stop) {
    return [...problems, 'it needs "read" (show a word, ask its meaning) or "write" (show a meaning, ask for the word), and not both'];
  }
  for (const field of ["clues", "others"] as const) {
    if (!Array.isArray(stop[field]) || stop[field].length === 0) {
      return [...problems, `"${field}" should be a list with at least one word`];
    }
  }
  const used = [stop[kindOf(stop)], ...stop.clues, ...stop.others].map(parts);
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
function experimentProblems(experiment: ExperimentFile, languages: Record<string, Language>): string[] {
  const problems = unknownFields(experiment, FIELDS);
  if (!isText(experiment.title)) problems.push('"title" is missing');
  if ("answers" in experiment && typeof experiment.answers !== "boolean") {
    problems.push('"answers" should be true or false');
  }
  for (const [kind, text] of Object.entries(experiment.questions ?? {})) {
    if (!Object.hasOwn(QUESTIONS, kind)) problems.push(`"questions" can have read and write, not "${kind}"`);
    else if (!isText(text) || text.split("{}").length !== 2) {
      problems.push(`the "${kind}" question needs one {} where the word goes`);
    }
  }
  const seen = new Set<string>();
  experiment.stops.forEach((stop, i) => {
    const where = `stop ${i + 1} (${stop.name ?? "no name"})`;
    if (!isText(stop.name)) problems.push(`${where}: "name" is missing`);
    else if (seen.has(stop.name)) problems.push(`${where}: another stop has this name`);
    seen.add(stop.name);
    const language = stop.language ?? experiment.language;
    if (!language) problems.push(`${where}: no language, here or at the top of the file`);
    else problems.push(...stopProblems(stop, wordsOf(languages[language]), language).map((p) => `${where}: ${p}`));
  });
  if (experiment.ending) {
    const { language } = experiment;
    const lexicon = wordsOf(language ? languages[language] : {});
    problems.push(...stripProblems(experiment.ending, lexicon, language).map((p) => `ending: ${p}`));
  }
  return [...new Set(problems)];
}

/** Thrown when files can't be played; `problems` has one line for each thing to fix. */
export class CannotPlay extends Error {
  readonly problems: string[];

  constructor(problems: string[]) {
    super(problems.join("\n"));
    this.problems = problems;
  }
}

/**
 * Load an experiment and its languages, ready to draw. `language` runs the
 * experiment on another language than the one its file names.
 */
export async function load(read: ReadFile, name: string, language?: string | null): Promise<Experiment> {
  const file = await read("experiments", name);
  if (!isObject(file) || !Array.isArray(file.stops) || !file.stops.every(isObject)) {
    throw new CannotPlay([`experiments/${name}.json: "stops" should be a list of { } objects`]);
  }
  if (file.stops.length === 0) throw new CannotPlay([`experiments/${name}.json: "stops" is empty`]);
  // what follows checks the rest of the file, field by field
  const experiment = (language ? { ...file, language } : file) as ExperimentFile;

  const languages: Record<string, Language> = {};
  const problems: string[] = [];
  for (const used of new Set([experiment.language, ...experiment.stops.map((stop) => stop.language)])) {
    if (!used) continue;
    languages[used] = (await read("languages", used)) as Language;
    problems.push(...languageProblems(languages[used]).map((p) => `languages/${used}.json: ${p}`));
  }
  if (problems.length === 0) {
    problems.push(...experimentProblems(experiment, languages).map((p) => `experiments/${name}.json: ${p}`));
  }
  if (problems.length) throw new CannotPlay(problems);

  const { title, title_in_arabic, intro, footer, answers } = experiment;
  return {
    title,
    title_in_arabic,
    intro,
    footer,
    answers,
    questions: { ...QUESTIONS, ...experiment.questions },
    stops: experiment.stops.map((stop) => {
      const used = (stop.language ?? experiment.language) as string;
      const lexicon = wordsOf(languages[used]);
      const { marks } = languages[used];
      return {
        name: stop.name,
        heading: stop.heading ?? stop.name,
        language: used,
        marks: marks ? MARKS[marks] : undefined,
        strip: stripOf(stop.strip, lexicon),
        puzzle: puzzleOf(stop, lexicon),
      };
    }),
    ending: stripOf(experiment.ending, wordsOf(experiment.language ? languages[experiment.language] : {})),
  };
}

export type Linked<T> = T & { next: Linked<T> | null };

// Link the stops into a list and return its head: each one has a `next`, and
// the player moves one stop at a time.
export function chain<T>(stops: T[]): Linked<T> | null {
  return stops.reduceRight<Linked<T> | null>((next, stop) => ({ ...stop, next }), null);
}

// Did the player pick the right option?
export function check(puzzle: Pick<Puzzle, "answer">, choice: string): boolean {
  return choice === puzzle.answer;
}

// The options in a random order (Fisher-Yates), so where the answer sits says
// nothing. The puzzle's own list is left as it was.
export function shuffled<T>(options: T[], random: () => number = Math.random): T[] {
  const copy = [...options];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}

// Rows as a table a spreadsheet, R or pandas can open. Every value is quoted,
// so a comma or a quote in a meaning stays in its cell.
export function csv(rows: object[]): string {
  const cell = (value: unknown) => `"${String(value).replaceAll('"', '""')}"`;
  return [Object.keys(rows[0] ?? {}), ...rows.map((row) => Object.values(row))]
    .map((row) => row.map(cell).join(","))
    .join("\n");
}
