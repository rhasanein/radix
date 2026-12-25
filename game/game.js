// Runs the page: loads an experiment, then walks its stops one at a time,
// drawing each strip and then its puzzle. Answering right opens the next stop.
//
//     game/                                        the story
//     game/?experiment=<name>                      experiments/<name>.json
//     game/?experiment=<name>&language=<name>      the same one, on another language

const storyEl = document.getElementById("story");
const params = new URLSearchParams(location.search);
const experimentName = params.get("experiment") ?? storyEl.dataset.experiment;
const languageName = params.get("language");

const SAVE_KEY = ["radix-game", experimentName, languageName].filter(Boolean).join(":");

// How many stops are solved. A browser can refuse storage (private windows,
// blocked cookies) or hold something that isn't a number; the game then starts
// from the beginning and still plays, it just won't remember.
function loadProgress() {
  try {
    const saved = Number(localStorage.getItem(SAVE_KEY));
    return Number.isInteger(saved) && saved > 0 ? saved : 0;
  } catch {
    return 0;
  }
}

function saveProgress(solved) {
  try {
    localStorage.setItem(SAVE_KEY, String(solved));
  } catch {
    // nothing to do: this visit goes on without a save
  }
}

// Fetch languages/<name>.json or experiments/<name>.json. The name comes from
// the address bar, so it can't be a path to somewhere else.
async function readFile(folder, name) {
  if (!/^[a-z0-9-]+$/.test(name)) throw new Error(`"${name}" is not a name for a file in ${folder}/`);
  const file = `${folder}/${name}.json`;
  const response = await fetch(file);
  if (!response.ok) throw new Error(`there is no ${file}`);
  try {
    return await response.json();
  } catch (error) {
    throw new Error(`${file} is not valid json: ${error.message}`);
  }
}

function esc(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

function showStrip(panels) {
  const strip = document.createElement("section");
  strip.className = "strip";
  strip.innerHTML = panels
    .map((p) => {
      const caption = p.caption ? `<p class="caption">${esc(p.caption)}</p>` : "";
      const speech = p.speech ? `<p class="speech">${esc(p.speech)}</p>` : "";
      return `<figure class="panel">${scene(p.scene)}${caption}${speech}</figure>`;
    })
    .join("");
  storyEl.append(strip);
}

// A word with a mark drawn under each letter.
function marked(word, marksOf) {
  const under = marksOf(word);
  const letters = [...word]
    .map((ch, i) => `<span class="letter">${esc(ch)}<i>${under[i] || "&nbsp;"}</i></span>`)
    .join("");
  return `<span class="marked" title="${esc(under.join(""))}">${letters}</span>`;
}

// How to show a word: with marks if its language has them, plain otherwise.
// <bdi> lets a word written right to left sit in a line that isn't.
function spell(stop, text) {
  const shown = stop.marks ? text.split(" ").map((word) => marked(word, stop.marks)).join(" ") : esc(text);
  return `<bdi>${shown}</bdi>`;
}

function question(stop, questions) {
  const { kind, ask } = stop.puzzle;
  const [before, after] = questions[kind].split("{}").map(esc);
  return before + (kind === "read" ? `<b>${spell(stop, ask)}</b>` : esc(ask)) + after;
}

// Show a stop's puzzle. `onSolved` runs once, on the right answer.
function showPuzzle(stop, questions, solved, onSolved) {
  const { puzzle } = stop;
  const section = document.createElement("section");
  section.className = "relay";
  section.innerHTML = `
    <h2>${esc(stop.heading)}</h2>
    <dl>${puzzle.clues.map((c) => `<dt>${spell(stop, c.say)}</dt><dd>${esc(c.means)}</dd>`).join("")}</dl>
    <p class="question">${question(stop, questions)}</p>
    <div class="options"></div>
    <p class="hint" role="status" hidden></p>`;

  const options = section.querySelector(".options");
  const hint = section.querySelector(".hint");
  const finish = () => {
    section.classList.add("done");
    hint.hidden = true;
    options.querySelectorAll("button").forEach((b) => {
      b.disabled = true;
      if (check(puzzle, b.textContent)) b.classList.add("right");
    });
  };

  for (const option of shuffled(puzzle.options)) {
    const button = document.createElement("button");
    button.dir = "auto";
    button.textContent = option;
    button.addEventListener("click", () => {
      if (check(puzzle, option)) {
        finish();
        onSolved();
      } else {
        button.classList.add("wrong");
        button.disabled = true;
        hint.textContent = puzzle.hint;
        hint.hidden = !puzzle.hint;
      }
    });
    options.append(button);
  }

  storyEl.append(section);
  if (solved) finish();
  return section;
}

// Draw the stops from the first, up to the one that isn't solved yet.
function play(experiment) {
  storyEl.innerHTML = "";
  const solvedCount = loadProgress();

  const visit = (stop, index) => {
    if (stop === null) {
      if (experiment.ending.length) showStrip(experiment.ending);
      return;
    }
    if (stop.strip.length) showStrip(stop.strip);
    const solved = index < solvedCount;
    const section = showPuzzle(stop, experiment.questions, solved, () => {
      saveProgress(index + 1);
      visit(stop.next, index + 1);
      section.nextElementSibling?.scrollIntoView({ behavior: "smooth", block: "start" });
    });
    if (solved) visit(stop.next, index + 1);
  };
  visit(chain(experiment.stops), 0);
}

function showFrame({ title, title_in_arabic: arabic, intro, footer }) {
  document.title = `radix · ${title}`;
  document.getElementById("title").innerHTML = esc(title) + (arabic ? ` <span lang="ar">${esc(arabic)}</span>` : "");
  document.getElementById("intro").textContent = intro ?? "";
  document.getElementById("footer").textContent = footer ?? "";
}

load(readFile, experimentName, languageName)
  .then((experiment) => {
    showFrame(experiment);
    play(experiment);
    document.getElementById("restart").addEventListener("click", () => {
      saveProgress(0);
      play(experiment);
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  })
  .catch((error) => {
    showFrame({ title: "radix", intro: "this one can't be played yet:" });
    storyEl.innerHTML = `<ul class="problems">${error.message.split("\n").map((p) => `<li>${esc(p)}</li>`).join("")}</ul>`;
    document.getElementById("restart").hidden = true;
  });
