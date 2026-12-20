// The route: a chain of relay planets between Alice and Bob.
//
// Each planet is a node with a `next`, so the route is a linked list: a
// message moves one node at a time, and only when Alice answers the
// relay's question in its own language. The last node is Bob's planet.

const lang = typeof module !== "undefined" ? require("./language.js") : { word, meaning };
const gammo = typeof module !== "undefined" ? require("./gammo.js") : { WORDS };

// say("klv.past", "svl.doer") is "kalav saavil"
function say(...terms) {
  return terms.map((t) => lang.word(...t.split("."))).join(" ");
}

// means("drm.doer") is "traveler"
function means(term) {
  return lang.meaning(...term.split("."));
}

// A clue: a phrase and what it means. One word gets its meaning from the
// language itself; a sentence spells its meaning out.
function clue(terms, english) {
  const list = [].concat(terms);
  return { say: say(...list), means: english ?? means(list[0]) };
}

// A gammo clue: the word and what it means, from gammo's lexicon.
function kin(word) {
  return { say: word, means: gammo.WORDS[word] };
}

const PLANETS = [
  {
    name: "castle",
    heading: "the door of the castle",
    speaks: "gammo",
    strip: [
      {
        scene: "castle",
        caption: "the living room, a long time ago. two children built a castle out of every cushion in the house.",
      },
      {
        scene: "inside",
        caption: "inside, time stopped at one moment. they speak gammo, and gammo only has the past.",
        speech: "qah! sah!",
      },
      { scene: "sign", caption: "a sign on the door. you only get in if you can read it." },
    ],
    puzzle: {
      clues: [kin("qah"), kin("sah"), kin("qahii")],
      ask: { say: "sahii" },
      options: [gammo.WORDS.sahii, gammo.WORDS.sah, gammo.WORDS.qahii, gammo.WORDS.bah],
      answer: gammo.WORDS.sahii,
      hint: "qah became qahii, one beat heavier. what did that do to 'sister'?",
      solved: "son. a heavier word is further from the moment: one generation down.",
    },
  },
  {
    name: "kelo",
    strip: [
      { scene: "sky", caption: "kelo, day 212. bob's ship went down somewhere past the relay chain." },
      {
        scene: "alice",
        caption: "tonight the relay woke up. it won't pass a message on until i answer it, and it only speaks vel.",
      },
      {
        scene: "radio",
        speech: say("klv.past", "klv.doer"),
        caption: "bob is on the other end. he sent a crib sheet.",
      },
    ],
    puzzle: {
      clues: [clue("klv.past"), clue("klv.doer"), clue("drm.past")],
      ask: { say: say("drm.doer") },
      options: [means("drm.doer"), means("drm.tool"), means("drm.result"), means("drm.past")],
      answer: means("drm.doer"),
      hint: "kalav and kaaliv share k, l and v. what did the long aa and the i do to 'spoke'?",
      solved: "the aa…i shape makes the one who does it. kaaliv speaks; daarim travels.",
    },
  },
  {
    name: "tesk",
    strip: [
      { scene: "sky", caption: "the message jumped one planet: tesk, a relay on a rock with no air." },
      { scene: "radio", speech: say("klv.tool"), caption: "a new shape. mi, then the root squeezed together." },
      { scene: "think", caption: "bob's notes say miklav is the thing in my hands. the thing you speak with." },
    ],
    puzzle: {
      clues: [clue("klv.past"), clue("klv.tool"), clue("drm.past")],
      ask: { means: means("drm.tool") },
      options: [say("drm.tool"), say("drm.doer"), say("drm.result"), say("drm.mutual")],
      answer: say("drm.tool"),
      hint: "miklav is k-l-v poured into mi…a…: the thing you do it with. what do you travel with?",
      solved: "midram. the thing you travel with. i could use one.",
    },
  },
  {
    name: "ondo",
    strip: [
      { scene: "sky", caption: "ondo doesn't ask for words. it asks for sentences." },
      { scene: "radio", speech: say("klv.past", "svl.doer"), caption: "kalav saavil: the friend spoke." },
      { scene: "think", caption: "the verb comes first. if vel works like arabic, the one who did it follows." },
    ],
    puzzle: {
      clues: [clue(["klv.past", "svl.doer"], "the friend spoke"), clue(["nmr.past", "nmr.doer"], "the star shone")],
      ask: { means: "the traveler waited" },
      options: [
        say("hzn.past", "drm.doer"),
        say("drm.doer", "hzn.past"),
        say("hzn.past", "drm.past"),
        say("hzn.doer", "drm.doer"),
      ],
      answer: say("hzn.past", "drm.doer"),
      hint: "first the verb, waited, then who did it, the traveler.",
      solved: "hazan daarim. the traveler waited. bob has been waiting a long time.",
    },
  },
  {
    name: "vael",
    strip: [
      { scene: "bob", caption: "vael, the last relay. bob is one jump away." },
      { scene: "radio", speech: say("klv.mutual") + "?", caption: "ta…aa…a. something done to each other?" },
      { scene: "think", caption: "if takaalav is 'spoke to each other', then bob is asking me something." },
    ],
    puzzle: {
      clues: [clue("klv.past"), clue("klv.mutual"), clue("drm.past")],
      ask: { say: say("drm.mutual") },
      options: [means("drm.mutual"), means("drm.past"), means("drm.doer"), means("drm.tool")],
      answer: means("drm.mutual"),
      hint: "ta…aa…a turned 'spoke' into 'spoke to each other'. do the same to 'traveled'.",
      solved: "tadaaram: we travel toward each other. yes, bob. yes.",
    },
  },
];

const ENDING = [
  { scene: "sky-linked", caption: "the last relay passed it on. every planet between us said yes." },
  { scene: "meet", caption: "two weeks later, on vael." },
  { scene: "meet-close", speech: say("klv.mutual"), caption: "bob had been practicing." },
];

// Link the planets into a list and return its head.
function chain(planets) {
  return planets.reduceRight((next, planet) => ({ ...planet, next }), null);
}

// Did the player pick the right option?
function check(puzzle, choice) {
  return choice === puzzle.answer;
}

if (typeof module !== "undefined") {
  module.exports = { PLANETS, ENDING, chain, check, say, means };
}
