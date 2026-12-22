// Runs the page: walks the route one planet at a time, drawing each
// planet's strip and then its relay's question. Answering right moves the
// message to the next node; the end of the list is Bob.

const SAVE_KEY = "radix-relay-solved";

// How many planets are solved. A browser can refuse storage (private windows,
// blocked cookies) or hold something that isn't a number; the game then starts
// from the castle and still plays, it just won't remember.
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

const storyEl = document.getElementById("story");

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
  return strip;
}

// A gammo word with its moving and still marks drawn under each letter.
function weighed(word) {
  const beats = marks(word);
  const letters = [...word]
    .map((ch, i) => `<span class="letter">${esc(ch)}<i>${beats[i] || "&nbsp;"}</i></span>`)
    .join("");
  return `<span class="weighed" title="${esc(scan(word))}">${letters}</span>`;
}

// How to show a word: weighed if the planet speaks gammo, plain otherwise.
function spell(planet, text) {
  return planet.speaks === "gammo" ? text.split(" ").map(weighed).join(" ") : esc(text);
}

function question(planet, ask) {
  return ask.say
    ? `what does <b>${spell(planet, ask.say)}</b> mean?`
    : `how would the relay say “${esc(ask.means)}”?`;
}

// Show a planet's question. `onSolved` runs once, on the right answer.
function showRelay(planet, solved, onSolved) {
  const { puzzle } = planet;
  const relay = document.createElement("section");
  relay.className = "relay";
  relay.innerHTML = `
    <h2>${esc(planet.heading ?? `relay · ${planet.name}`)}</h2>
    <dl>${puzzle.clues.map((c) => `<dt>${spell(planet, c.say)}</dt><dd>${esc(c.means)}</dd>`).join("")}</dl>
    <p class="question">${question(planet, puzzle.ask)}</p>
    <div class="options"></div>
    <p class="hint" role="status" hidden></p>`;

  const options = relay.querySelector(".options");
  const finish = () => {
    relay.classList.add("done");
    relay.querySelector(".hint").hidden = true;
    options.querySelectorAll("button").forEach((b) => {
      b.disabled = true;
      if (check(puzzle, b.textContent)) b.classList.add("right");
    });
  };

  for (const option of shuffled(puzzle.options)) {
    const button = document.createElement("button");
    button.textContent = option;
    button.addEventListener("click", () => {
      if (check(puzzle, option)) {
        finish();
        onSolved();
      } else {
        button.classList.add("wrong");
        button.disabled = true;
        const hint = relay.querySelector(".hint");
        hint.textContent = puzzle.hint;
        hint.hidden = false;
      }
    });
    options.append(button);
  }

  storyEl.append(relay);
  if (solved) finish();
  return relay;
}

// Draw the route from the head, up to the first unsolved planet.
function play() {
  storyEl.innerHTML = "";
  const solvedCount = loadProgress();

  const visit = (node, index) => {
    if (node === null) {
      showStrip(ENDING);
      return;
    }
    showStrip(node.strip);
    const solved = index < solvedCount;
    const relay = showRelay(node, solved, () => {
      saveProgress(index + 1);
      visit(node.next, index + 1);
      relay.nextElementSibling.scrollIntoView({ behavior: "smooth", block: "start" });
    });
    if (solved) visit(node.next, index + 1);
  };
  visit(chain(PLANETS), 0);
}

document.getElementById("restart").addEventListener("click", () => {
  saveProgress(0);
  play();
  window.scrollTo({ top: 0, behavior: "smooth" });
});

play();
