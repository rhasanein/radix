// Reads a language file from languages/. This code knows no language: what a
// word looks like and what it means is all in the file.
//
// A file can list its words, meaning first: "words": { "house": "bayt" }.
// Or it can give the rule that builds them. A pattern is a word with slots,
// a root is the letters that fill them, and "forms" says what each filled
// pattern means:
//
//     "patterns": { "past": "1a2a3a", "place": "ma12a3" },
//     "roots": { "write": { "letters": "ktb", "forms": { "past": "wrote", "place": "desk" } } }
//
// makes the words write.past (kataba, "wrote") and write.place (maktab,
// "desk"). Endings are patterns too: "123-mi" is a stem and a suffix.

import { MARKS } from "./marks.ts";

/** A file in languages/. */
export type Language = {
  about?: string;
  marks?: string;
  words?: Record<string, string>;
  patterns?: Record<string, string>;
  roots?: Record<string, { letters: string; forms: Record<string, string> }>;
};

export type Word = { say: string; means: string };

/** Every word of a language, by the name experiments use for it. */
export type Lexicon = Map<string, Word>;

export const isText = (value: unknown): value is string =>
  typeof value === "string" && value.trim() !== "";
export const isObject = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null && !Array.isArray(value);

// A misspelled field would otherwise be ignored without a word.
export function unknownFields(object: object, known: string[]): string[] {
  return Object.keys(object)
    .filter((field) => !known.includes(field))
    .map((field) => `"${field}" is not a field here. the fields are ${known.join(", ")}`);
}

// pour("ktb", "1aa2i3") is "kaatib": each digit is a slot for one letter.
export function pour(letters: string, pattern: string): string {
  return pattern.replace(/[1-9]/g, (slot) => [...letters][Number(slot) - 1]);
}

// "write.past" -> { say: "kataba", means: "wrote" }
export function wordsOf({ words = {}, patterns = {}, roots = {} }: Language): Lexicon {
  const all: Lexicon = new Map();
  for (const [means, say] of Object.entries(words)) all.set(means, { say, means });
  for (const [root, { letters, forms }] of Object.entries(roots)) {
    for (const [pattern, means] of Object.entries(forms)) {
      all.set(`${root}.${pattern}`, { say: pour(letters, patterns[pattern]), means });
    }
  }
  return all;
}

// Everything wrong with a language file, for the person who wrote it.
export function languageProblems(file: unknown): string[] {
  if (!isObject(file)) return ["a language is one { } object"];
  const problems = unknownFields(file, ["about", "marks", "words", "patterns", "roots"]);
  const { words = {}, patterns = {}, roots = {}, marks } = file;
  if (!isObject(words)) return [...problems, `"words" should be a { } object`];
  if (!isObject(patterns)) return [...problems, `"patterns" should be a { } object`];
  if (!isObject(roots)) return [...problems, `"roots" should be a { } object`];

  for (const [means, say] of Object.entries(words)) {
    if (!isText(say)) problems.push(`the word for "${means}" should be text`);
  }
  for (const [pattern, shape] of Object.entries(patterns)) {
    if (!isText(shape)) problems.push(`pattern "${pattern}" should be text, like "1a2a3"`);
  }
  for (const [root, entry] of Object.entries(roots)) {
    if (!isObject(entry) || !isText(entry.letters) || !isObject(entry.forms)) {
      problems.push(`root "${root}" needs "letters" and "forms"`);
      continue;
    }
    const count = [...entry.letters].length;
    for (const [pattern, means] of Object.entries(entry.forms)) {
      const shape = patterns[pattern];
      if (!Object.hasOwn(patterns, pattern)) {
        problems.push(`root "${root}" uses pattern "${pattern}", which is not in "patterns"`);
      } else if (isText(shape) && Math.max(0, ...(shape.match(/[1-9]/g) ?? []).map(Number)) > count) {
        problems.push(`pattern "${pattern}" (${shape}) has more slots than "${root}" has letters (${entry.letters})`);
      }
      if (!isText(means)) problems.push(`${root}.${pattern} needs a meaning`);
      if (Object.hasOwn(words, `${root}.${pattern}`)) problems.push(`${root}.${pattern} is in "words" and in "roots"`);
    }
  }
  if (problems.length) return problems;

  const all = wordsOf(file as Language);
  if (all.size === 0) problems.push('it has no words: give it "words", or "patterns" and "roots"');
  if (marks === undefined) return problems;
  if (!isText(marks) || !Object.hasOwn(MARKS, marks)) {
    return [...problems, `"marks" can be ${Object.keys(MARKS).join(", ")}, not "${marks}"`];
  }
  for (const { say } of all.values()) {
    try {
      say.split(" ").forEach((word) => MARKS[marks](word));
    } catch (error) {
      problems.push((error as Error).message);
    }
  }
  return problems;
}
