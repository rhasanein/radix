// Runs the page: walks the route one planet at a time, drawing each
// planet's strip and then its relay's question. Answering right moves the
// message to the next node; the end of the list is Bob.

const SAVE_KEY = "radix-relay-solved";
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
  const letters = [...word]
    .map((ch, i) => `<span class="letter">${esc(ch)}<i>${marks(word)[i] || "&nbsp;"}</i></span>`)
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
    <p class="hint" hidden></p>
    <p class="solved" hidden></p>`;

  const options = relay.querySelector(".options");
  const finish = () => {
    relay.classList.add("done");
    options.querySelectorAll("button").forEach((b) => (b.disabled = true));
    const line = relay.querySelector(".solved");
    line.textContent = puzzle.solved;
    line.hidden = false;
  };

  for (const option of puzzle.options) {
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
  const solvedCount = Number(localStorage.getItem(SAVE_KEY) || 0);

  const visit = (node, index) => {
    if (node === null) {
      showStrip(ENDING);
      return;
    }
    showStrip(node.strip);
    const solved = index < solvedCount;
    const relay = showRelay(node, solved, () => {
      localStorage.setItem(SAVE_KEY, String(index + 1));
      visit(node.next, index + 1);
      relay.nextElementSibling.scrollIntoView({ behavior: "smooth", block: "start" });
    });
    if (solved) visit(node.next, index + 1);
  };
  visit(chain(PLANETS), 0);
}

document.getElementById("restart").addEventListener("click", () => {
  localStorage.removeItem(SAVE_KEY);
  play();
  window.scrollTo({ top: 0, behavior: "smooth" });
});

play();
