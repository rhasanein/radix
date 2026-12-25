// Gammo's sound and weight layers, after al-Khalil's prosody.
//
// Every letter of a word is either moving (it carries a vowel: /) or still
// (it carries nothing: o). A long vowel is a moving letter plus a still one,
// so in "qahii" the h moves and the second i is held: qa-hi-i, //o.
// Words are built from al-Khalil's six shapes and nothing else.
//
// These are only the rules of its sound. The words are in languages/gammo.json.

export const CONSONANTS = "bjdhwztklmnsfq"; // abjad order, as the children kept it
export const VOWELS = "aiu";

// The six shapes, lightest first, with al-Khalil's names.
export const SHAPES: Record<string, string> = {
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
export function marks(word: string): string[] {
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
export function scan(word: string): string {
  return marks(word).join("");
}

// "//o/o" -> ["//o", "/o"]. Each still letter closes a shape; a moving
// letter left at the end joins the cord before it into a split peg (/o/).
export function shapes(beats: string): string[] {
  if (!/^[/o]+$/.test(beats)) throw new Error(`"${beats}": beats are written with / and o`);
  if (beats.startsWith("o")) throw new Error(`${beats}: a word starts on a moving letter`);
  if (beats.includes("oo")) throw new Error(`${beats}: two still letters touch`);
  const parts: string[] = beats.match(/\/*o|\/+$/g) ?? [];
  const tail = parts.at(-1);
  if (tail === "/" && parts.at(-2) === "/o") parts.splice(-2, 2, "/o/");
  for (const part of parts) {
    if (!(part in SHAPES)) throw new Error(`${beats}: ${part} is not one of the six shapes`);
  }
  return parts;
}

// How far a word is from the moment: its number of beats.
export function weight(word: string): number {
  return scan(word).length;
}

// Each word and the same word one step further from the moment: one
// generation down, or further back in time.
export const HEAVIER: Record<string, string> = {
  qah: "qahii",
  sah: "sahii",
  nam: "nawam",
};

// heavier("qah") is "qahii". Throws on a word with no heavier form yet.
export function heavier(word: string): string {
  if (!(word in HEAVIER)) throw new Error(`${word} has no heavier form`);
  return HEAVIER[word];
}

// Maria says d and k as t.
export function maria(word: string): string {
  return word.replace(/[dk]/g, "t");
}
