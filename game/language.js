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

const { MARKS: knownMarks } = typeof module !== "undefined" ? require("./marks.js") : { MARKS };

const isText = (value) => typeof value === "string" && value.trim() !== "";
const isObject = (value) => typeof value === "object" && value !== null && !Array.isArray(value);

// A misspelled field would otherwise be ignored without a word.
function unknownFields(object, known) {
  return Object.keys(object)
    .filter((field) => !known.includes(field))
    .map((field) => `"${field}" is not a field here. the fields are ${known.join(", ")}`);
}

// pour("ktb", "1aa2i3") is "kaatib": each digit is a slot for one letter.
function pour(letters, pattern) {
  return pattern.replace(/[1-9]/g, (slot) => [...letters][slot - 1]);
}

// Every word of a language, by the name experiments use for it:
// "write.past" -> { say: "kataba", means: "wrote" }.
function wordsOf({ words = {}, patterns = {}, roots = {} }) {
  const all = new Map();
  for (const [means, say] of Object.entries(words)) all.set(means, { say, means });
  for (const [root, { letters, forms }] of Object.entries(roots)) {
    for (const [pattern, means] of Object.entries(forms)) {
      all.set(`${root}.${pattern}`, { say: pour(letters, patterns[pattern]), means });
    }
  }
  return all;
}

// Everything wrong with a language file, for the person who wrote it.
function languageProblems(language) {
  if (!isObject(language)) return ["a language is one { } object"];
  const problems = unknownFields(language, ["about", "marks", "words", "patterns", "roots"]);
  const { words = {}, patterns = {}, roots = {} } = language;
  for (const [field, value] of Object.entries({ words, patterns, roots })) {
    if (!isObject(value)) return [...problems, `"${field}" should be a { } object`];
  }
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
      if (!Object.hasOwn(patterns, pattern)) {
        problems.push(`root "${root}" uses pattern "${pattern}", which is not in "patterns"`);
      } else if (isText(patterns[pattern]) && Math.max(0, ...(patterns[pattern].match(/[1-9]/g) ?? [])) > count) {
        problems.push(`pattern "${pattern}" (${patterns[pattern]}) has more slots than "${root}" has letters (${entry.letters})`);
      }
      if (!isText(means)) problems.push(`${root}.${pattern} needs a meaning`);
      if (Object.hasOwn(words, `${root}.${pattern}`)) problems.push(`${root}.${pattern} is in "words" and in "roots"`);
    }
  }
  if (problems.length) return problems;

  const all = wordsOf(language);
  if (all.size === 0) problems.push('it has no words: give it "words", or "patterns" and "roots"');
  if ("marks" in language) {
    if (!Object.hasOwn(knownMarks, language.marks)) {
      problems.push(`"marks" can be ${Object.keys(knownMarks).join(", ")}, not "${language.marks}"`);
    } else {
      for (const { say } of all.values()) {
        try {
          say.split(" ").forEach(knownMarks[language.marks]);
        } catch (error) {
          problems.push(error.message);
        }
      }
    }
  }
  return problems;
}

if (typeof module !== "undefined") {
  module.exports = { isText, isObject, unknownFields, pour, wordsOf, languageProblems };
}
