// Each outline is two numbers: [lobes, depth]
const SHAPES = { wavy: [5, 10], spiky: [8, 22] };
const TEXTURES = ["stripes", "dots"];

// One id per session, made once: sending it again can't store it twice.
const session = crypto.randomUUID();

// Send the results and tell the participant how it went.
async function sendResults() {
  const status = document.getElementById("status");
  const retry = document.getElementById("retry");
  retry.classList.add("hidden");

  const api = apiFor(location.hostname);
  if (!api) {
    status.textContent = "this page doesn't send your answers anywhere. download them to keep them.";
    return;
  }
  status.textContent = "saving your answers…";
  try {
    await save(api, { id: session, rows: results });
    status.textContent = "your answers are saved.";
  } catch (error) {
    console.error("could not save:", error);
    status.textContent = "your answers could not be saved. try again, or download them instead.";
    retry.classList.remove("hidden");
  }
}

function blobPath(lobes, depth) {
  let d = "";
  for (let i = 0; i <= 100; i++) {
    const angle = (i / 100) * 2 * Math.PI;
    const r = 70 + depth * Math.sin(lobes * angle);
    const x = 100 + r * Math.cos(angle);
    const y = 100 + r * Math.sin(angle);
    d += (i === 0 ? "M" : "L") + x + " " + y + " ";
  }
  return d + "Z";
}

function blobSVG(shape, texture) {
  const [lobes, depth] = SHAPES[shape];
  return `<svg width="160" height="160" viewBox="0 0 200 200">
    <path d="${blobPath(lobes, depth)}" fill="url(#${texture})" stroke="black" stroke-width="2"/>
  </svg>`;
}

// The one item in the list that isn't `item`
function other(list, item) {
  return list.find((x) => x !== item);
}

// A shuffled copy of the array (Fisher-Yates)
function shuffle(array) {
  const copy = [...array];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}

// 4 trials: every outline × texture is the target once
const shapeNames = Object.keys(SHAPES);
const trials = [];
for (const shape of shapeNames) {
  for (const texture of TEXTURES) {
    trials.push({ shape, texture });
  }
}

const order = shuffle(trials);
const results = [];
let language = "";
let current = 0;
let shownAt = 0;

function showTrial() {
  const t = order[current];
  const options = shuffle([
    { match: "outline", shape: t.shape, texture: other(TEXTURES, t.texture) },
    { match: "texture", shape: other(shapeNames, t.shape), texture: t.texture },
    { match: "neither", shape: other(shapeNames, t.shape), texture: other(TEXTURES, t.texture) },
  ]);

  document.getElementById("progress").textContent = `trial ${current + 1} of ${order.length}`;
  document.getElementById("target").innerHTML = blobSVG(t.shape, t.texture);

  const box = document.getElementById("options");
  box.innerHTML = "";
  options.forEach((option, position) => {
    const button = document.createElement("button");
    button.innerHTML = blobSVG(option.shape, option.texture);
    button.onclick = () => choose(t, option, position);
    box.appendChild(button);
  });

  shownAt = performance.now();
}

function choose(t, option, position) {
  results.push({
    language,
    trial: current + 1,
    target: `${t.shape}-${t.texture}`,
    choice: option.match,
    position: position + 1,
    ms: Math.round(performance.now() - shownAt),
  });
  current++;
  if (current < order.length) {
    showTrial();
  } else {
    sendResults();
    document.getElementById("game").classList.add("hidden");
    document.getElementById("done").classList.remove("hidden");
  }
}

function downloadCSV() {
  const header = "language,trial,target,choice,position,ms";
  const rows = results.map((r) =>
    [r.language, r.trial, r.target, r.choice, r.position, r.ms].join(",")
  );
  const file = new Blob([[header, ...rows].join("\n")], { type: "text/csv" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(file);
  link.download = "radix-results.csv";
  link.click();
}

document.getElementById("begin").onclick = () => {
  language = document.getElementById("language").value;
  document.getElementById("start").classList.add("hidden");
  document.getElementById("game").classList.remove("hidden");
  showTrial();
};

document.getElementById("retry").onclick = sendResults;
document.getElementById("download").onclick = downloadCSV;
