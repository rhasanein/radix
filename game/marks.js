// Marks a language can have drawn under its letters, by the name a language
// file uses in "marks". Each is a function from a word to one mark per letter.

const { marks: khalil } = typeof module !== "undefined" ? require("./gammo.js") : { marks };

const MARKS = { khalil };

if (typeof module !== "undefined") {
  module.exports = { MARKS };
}
