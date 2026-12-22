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

// The mark each letter carries: "/" for moving, "o" for still, and "" for a
// short vowel, which is not a beat of its own (it made its consonant move).
// marks("qahii") is ["/", "", "/", "", "o"]. Throws on a letter gammo does
// not have, or on a vowel standing alone (at the start of a word, or a third
// vowel in a row).
function marks(word) {
  return [...word].map((ch, i) => {
    const prev = word[i - 1];
    if (CONSONANTS.includes(ch)) return VOWELS.includes(word[i + 1]) ? "/" : "o";
    if (!VOWELS.includes(ch)) throw new Error(`${word}: gammo has no "${ch}"`);
    if (prev === undefined) throw new Error(`${word}: no vowel stands alone`);
    if (!VOWELS.includes(prev)) return "";
    if (prev !== ch || VOWELS.includes(word[i - 2])) throw new Error(`${word}: no vowel stands alone`);
    return "o"; // the held half of a long vowel
  });
}

// "qahii" -> "//o": the word's beats, its marks read in a row.
function scan(word) {
  return marks(word).join("");
}

// "//o/o" -> ["//o", "/o"]. Each still letter closes a shape; a moving
// letter left at the end joins the cord before it into a split peg (/o/).
function shapes(beats) {
  if (!/^[/o]+$/.test(beats)) throw new Error(`"${beats}": beats are written with / and o`);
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

// The words so far, with what they mean. The kin words are Raghad's own:
// one consonant names the person and -ah makes it kin.
const WORDS = {
  mah: "mama",
  bah: "baba",
  qah: "sister",
  sah: "brother",
  qahii: "daughter",
  sahii: "son",
  nam: "slept, one night",
  nawam: "slept for years",
};

// Each word and the same word one step further from the moment: one
// generation down, or further back in time.
const HEAVIER = {
  qah: "qahii",
  sah: "sahii",
  nam: "nawam",
};

// heavier("qah") is "qahii". Throws on a word with no heavier form yet.
function heavier(word) {
  if (!(word in HEAVIER)) throw new Error(`${word} has no heavier form`);
  return HEAVIER[word];
}

// Maria says d and k as t.
function maria(word) {
  return word.replace(/[dk]/g, "t");
}

if (typeof module !== "undefined") {
  module.exports = { CONSONANTS, VOWELS, SHAPES, WORDS, HEAVIER, marks, scan, shapes, weight, heavier, maria };
}
