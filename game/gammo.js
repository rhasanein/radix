// Gammo's sound and weight layers, after al-Khalil's prosody.
//
// Every letter of a word is either moving (it carries a vowel: /) or still
// (it carries nothing: o). A long vowel is a moving letter plus a still one,
// so in "qahii" the h moves and the second i is held: qa-hi-i, //o.
// Words are built from al-Khalil's six shapes and nothing else.

const CONSONANTS = "bjdhwztklmnsfq"; // abjad order, as the children kept it
const VOWELS = "aiu";

// The six shapes, lightest first, with al-Khalil's names.
const SHAPES = {
  "/o": "sabab khafif",
  "//": "sabab thaqil",
  "//o": "watad majmu'",
  "/o/": "watad mafruq",
  "///o": "fasila sughra",
  "////o": "fasila kubra",
};

// "qahii" -> "//o". Throws on a letter gammo does not have, or on a vowel
// standing alone (at the start of a word, or a third vowel in a row).
function scan(word) {
  let beats = "";
  for (let i = 0; i < word.length; i++) {
    const ch = word[i];
    const prev = word[i - 1];
    if (CONSONANTS.includes(ch)) {
      beats += VOWELS.includes(word[i + 1]) ? "/" : "o";
    } else if (VOWELS.includes(ch)) {
      if (prev === undefined) throw new Error(`${word}: no vowel stands alone`);
      if (VOWELS.includes(prev)) {
        if (prev !== ch || VOWELS.includes(word[i - 2])) {
          throw new Error(`${word}: no vowel stands alone`);
        }
        beats += "o"; // the held half of a long vowel
      }
      // a short vowel is not a beat of its own: it made its consonant move
    } else {
      throw new Error(`${word}: gammo has no "${ch}"`);
    }
  }
  return beats;
}

// "//o/o" -> ["//o", "/o"]. Each still letter closes a shape; a moving
// letter left at the end joins the cord before it into a split peg (/o/).
function shapes(beats) {
  if (beats.startsWith("o")) throw new Error(`${beats}: a word starts on a moving letter`);
  if (beats.includes("oo")) throw new Error(`${beats}: two still letters touch`);
  const parts = beats.match(/\/*o|\/+$/g) ?? [];
  const tail = parts.at(-1);
  if (tail === "/" && parts.at(-2) === "/o") parts.splice(-2, 2, "/o/");
  for (const part of parts) {
    if (!(part in SHAPES)) throw new Error(`${beats}: ${part} is not one of the six shapes`);
  }
  return parts;
}

// How far a word is from the moment: its number of beats.
function weight(word) {
  return scan(word).length;
}

// Maria says d and k as t.
function maria(word) {
  return word.replace(/[dk]/g, "t");
}

if (typeof module !== "undefined") {
  module.exports = { CONSONANTS, VOWELS, SHAPES, scan, shapes, weight, maria };
}
