// The page around the compiler. The compiler is the same Python as on the
// command line, run in the browser by Pyodide, so there is no server to ask
// and no second copy of the grammar to keep in step.

const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";

const EXAMPLES = [
  ["ضربت موسى سلمى", "the verb's ending decides"],
  ["ضرب خالدًا زيد", "a noun's ending decides"],
  ["أكل الخبز موسى", "common sense decides"],
  ["أكل الخبزُ موسى", "an ending beats common sense"],
  ["ضربت موسى عيسى", "nobody could have done it"],
];

const $ = (id) => document.getElementById(id);

function element(tag, text = "", attributes = {}) {
  const made = document.createElement(tag);
  made.textContent = text;
  for (const [name, value] of Object.entries(attributes)) made.setAttribute(name, value);
  return made;
}

// Python's own files, put where Python will find them.
async function loadCompiler() {
  const { loadPyodide } = await import(PYODIDE);
  const python = await loadPyodide();
  const files = await (await get("files.json")).json();
  await Promise.all(files.map(async (name) => {
    const folder = `/radix/${name.split("/").slice(0, -1).join("/")}`;
    const text = await (await get(`../${name}`)).text();
    python.FS.mkdirTree(folder);
    python.FS.writeFile(`/radix/${name}`, text);
  }));
  python.runPython(`import sys; sys.path[:0] = ["/radix", "/radix/try"]`);
  const look = python.pyimport("answer").look;
  return (sentence, clues) => JSON.parse(look(sentence, python.toPy(clues)));
}

async function get(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  return response;
}

function draw(found, clues) {
  $("readings").replaceChildren();
  $("program").hidden = !found.program;
  $("program").textContent = found.program ?? "";
  if (found.error) {
    $("answer").textContent = found.error;
    $("why").textContent = "";
    return;
  }
  const best = found.readings[found.best];
  $("answer").textContent = best ? best.english : "no answer";
  $("why").textContent = reason(found, clues);
  found.readings.forEach((reading, i) => {
    const box = element("section", "", { class: i === found.best ? "reading chosen" : "reading" });
    box.append(element("h2", reading.english));
    const list = element("dl");
    for (const verdict of reading.verdicts) {
      list.append(
        element("dt", `${name(verdict.mechanism)}: ${stance(verdict)}`),
        // English, even when it opens with an Arabic word
        element("dd", verdict.reason, { dir: "ltr" }),
      );
    }
    box.append(list);
    $("readings").append(box);
  });
}

function reason(found, clues) {
  if (!clues.length) return "with every clue off, nothing tells the two readings apart.";
  if (found.status === "ungrammatical") return "both readings break a rule of the grammar.";
  if (found.status === "ambiguous") return "the clues that are on don't tell the two readings apart.";
  return `decided by ${name(found.decided_by)}.`;
}

const name = (clue) => clue.replace("_", " ");

function stance({ stance, fatal }) {
  if (fatal) return "rules it out";
  return { supports: "for", opposes: "against", silent: "says nothing" }[stance];
}

function listWords({ nouns, verbs }) {
  for (const { word, gloss } of [...verbs, ...nouns]) {
    const item = element("li", `${gloss} `);
    item.append(element("span", word, { lang: "ar", dir: "rtl" }));
    $("words").append(item);
  }
}

async function start() {
  for (const [sentence, what] of EXAMPLES) {
    const button = element("button", "", { type: "button" });
    button.append(element("span", sentence, { lang: "ar", dir: "rtl" }), element("span", what));
    button.addEventListener("click", () => {
      $("sentence").value = sentence;
      $("sentence").dispatchEvent(new Event("input", { bubbles: true }));
    });
    $("examples").append(button);
  }
  let look;
  try {
    listWords(await (await get("../radix/data/lexicon.json")).json());
    look = await loadCompiler();
  } catch (error) {
    console.error(error);
    $("answer").textContent = "the compiler didn't load. check your connection and reload the page.";
    return;
  }
  const update = () => {
    const clues = [...$("clues").querySelectorAll("input:checked")].map((box) => box.value);
    draw(look($("sentence").value, clues), clues);
  };
  $("sentence").addEventListener("input", update);
  $("clues").addEventListener("change", update);
  update();
}

start();
