// The language the relays speak. A placeholder until the real one is in.
//
// Every word is a root poured into a pattern, the way Arabic builds words:
// the root is three consonants that carry the meaning (k-l-v, "speak"), and
// the pattern says where the vowels go and what kind of word it is
// ("1aa2i3" is the one who does it: kaaliv, "speaker"). Digits 1, 2 and 3 in
// a pattern are the slots for the root's three consonants.

const PATTERNS = {
  past: { shape: "1a2a3", means: "did it" },
  doer: { shape: "1aa2i3", means: "the one who does it" },
  tool: { shape: "mi12a3", means: "the thing you do it with" },
  result: { shape: "1u2uu3", means: "what doing it leaves behind" },
  mutual: { shape: "ta1aa2a3", means: "did it to each other" },
};

// Each root lists the English for the patterns it takes. A root does not
// take every pattern, just as كتب gives مكتب but جلس gives no مجلوس.
const ROOTS = {
  klv: {
    past: "spoke",
    doer: "speaker",
    tool: "radio",
    result: "message",
    mutual: "spoke to each other",
  },
  drm: {
    past: "traveled",
    doer: "traveler",
    tool: "ship",
    result: "journey",
    mutual: "traveled toward each other",
  },
  svl: { past: "befriended", doer: "friend", mutual: "became friends" },
  nmr: { past: "shone", doer: "star", tool: "lamp" },
  hzn: { past: "waited", doer: "the one who waits", result: "the wait" },
};

// The word for a root in a pattern: word("klv", "doer") is "kaaliv".
function word(root, pattern) {
  if (!(root in ROOTS)) throw new Error(`unknown root: ${root}`);
  if (!(pattern in PATTERNS)) throw new Error(`unknown pattern: ${pattern}`);
  if (!(pattern in ROOTS[root])) throw new Error(`${root} has no ${pattern} form`);
  return PATTERNS[pattern].shape.replace(/[123]/g, (slot) => root[slot - 1]);
}

// What a word means in English: meaning("klv", "doer") is "speaker".
function meaning(root, pattern) {
  word(root, pattern); // same checks
  return ROOTS[root][pattern];
}

// Pull a word apart again: analyze("kaaliv") is { root: "klv", pattern: "doer" }.
// Returns null for a word the language cannot make.
function analyze(text) {
  for (const [pattern, { shape }] of Object.entries(PATTERNS)) {
    if (shape.length !== text.length) continue;
    const slots = [];
    const fits = [...shape].every((ch, i) => {
      if ("123".includes(ch)) {
        slots[ch - 1] = text[i];
        return true;
      }
      return ch === text[i];
    });
    const root = slots.join("");
    if (fits && root in ROOTS && pattern in ROOTS[root]) return { root, pattern };
  }
  return null;
}

if (typeof module !== "undefined") {
  module.exports = { PATTERNS, ROOTS, word, meaning, analyze };
}
