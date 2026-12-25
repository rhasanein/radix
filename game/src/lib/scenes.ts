// The drawings: one function per scene, each returning an SVG string.
//
// Everything is ink on paper: black lines, two greys for wash, and the
// #ink filter (defined in Game.svelte) to make the lines wobble a little.

const W = 300;
const H = 225;

// Stars at the same places every time, so a redraw never jumps.
function stars(count: number, seed: number, color = "white") {
  let s = seed;
  const rand = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  let out = "";
  for (let i = 0; i < count; i++) {
    out += `<circle cx="${(rand() * W).toFixed(1)}" cy="${(rand() * H).toFixed(1)}" r="${(rand() * 1.4 + 0.4).toFixed(1)}" fill="${color}"/>`;
  }
  return out;
}

// A person in a suit, standing at (x, y) on their feet.
// visor "round" is Alice, "square" is Bob.
function astronaut(x: number, y: number, scale: number, { visor = "round", flip = false, radio = false } = {}) {
  const face =
    visor === "round"
      ? `<ellipse cx="5" cy="-62" rx="11" ry="8" fill="#222"/>`
      : `<rect x="-6" y="-69" width="21" height="13" rx="3" fill="#222"/>`;
  const held = radio
    ? `<rect x="22" y="-34" width="16" height="12" fill="#888" stroke="black" stroke-width="2"/>
       <line x1="34" y1="-34" x2="40" y2="-50" stroke="black" stroke-width="2"/>`
    : "";
  return `<g transform="translate(${x} ${y}) scale(${flip ? -scale : scale} ${scale})">
    <rect x="-24" y="-42" width="9" height="28" rx="2" fill="#888" stroke="black" stroke-width="2"/>
    <path d="M-8 -4 L-10 22 M8 -4 L10 22" stroke="black" stroke-width="10" stroke-linecap="round"/>
    <path d="M-8 -4 L-10 22 M8 -4 L10 22" stroke="#bbb" stroke-width="5" stroke-linecap="round"/>
    <rect x="-16" y="-44" width="32" height="44" rx="9" fill="#bbb" stroke="black" stroke-width="2.5"/>
    <path d="M12 -36 L26 -26" stroke="black" stroke-width="7" stroke-linecap="round"/>
    <path d="M12 -36 L26 -26" stroke="#bbb" stroke-width="3" stroke-linecap="round"/>
    ${held}
    <circle cx="0" cy="-62" r="19" fill="white" stroke="black" stroke-width="2.5"/>
    ${face}
    <path d="M-4 -81 L-8 -92" stroke="black" stroke-width="2"/><circle cx="-8" cy="-93" r="2.5"/>
  </g>`;
}

function ground(color = "#ddd") {
  return `<path d="M0 170 Q150 150 300 172 L300 225 L0 225 Z" fill="${color}" stroke="black" stroke-width="2.5"/>
    <path d="M30 190 q10 -4 20 0 M200 200 q12 -5 24 0 M120 210 q8 -3 16 0" stroke="black" fill="none" stroke-width="1.5"/>`;
}

function tower(x: number) {
  return `<g transform="translate(${x} 0)">
    <path d="M0 168 L14 60 L28 168 M4 140 L24 140 M7 112 L21 112 M10 86 L18 86 M4 140 L21 112 M24 140 L7 112"
      fill="none" stroke="black" stroke-width="2"/>
    <circle cx="14" cy="56" r="5" fill="white" stroke="black" stroke-width="2"/>
    <path d="M24 48 q6 8 0 16 M30 42 q10 14 0 28" fill="none" stroke="black" stroke-width="1.5"/>
  </g>`;
}

// A path is its point at t, for t from 0 to 1.
type Path = (t: number) => [number, number];

// A double helix along a path: two strands and their rungs, the trail a
// message leaves between planets. `at(t)` gives the path's point for t in 0..1.
function helix(at: Path, amp = 12, turns = 4) {
  const frame = (t: number) => {
    const [x, y] = at(t);
    const [x2, y2] = at(Math.min(t + 0.001, 1));
    const [x1, y1] = at(Math.max(t - 0.001, 0));
    const len = Math.hypot(x2 - x1, y2 - y1);
    return [x, y, -(y2 - y1) / len, (x2 - x1) / len];
  };
  const point = (t: number, sign: number) => {
    const [x, y, nx, ny] = frame(t);
    const w = sign * amp * Math.sin(2 * Math.PI * turns * t);
    return `${(x + nx * w).toFixed(1)} ${(y + ny * w).toFixed(1)}`;
  };
  const strand = (sign: number) =>
    Array.from({ length: 121 }, (_, i) => `${i ? "L" : "M"}${point(i / 120, sign)}`).join(" ");
  const rungs = Array.from({ length: 59 }, (_, i) => {
    const t = (i + 1) / 60;
    return `M${point(t, 1)} L${point(t, -1)}`;
  }).join(" ");
  return `<path d="${rungs}" stroke="#999" stroke-width="1.2"/>
    <path d="${strand(-1)}" fill="none" stroke="#888" stroke-width="2.5"/>
    <path d="${strand(1)}" fill="none" stroke="black" stroke-width="2.5"/>`;
}

// A path along a circle, for helix(): most of a loop around (cx, cy).
function arc(cx: number, cy: number, r: number, from: number, to: number): Path {
  return (t) => {
    const a = ((from + (to - from) * t) * Math.PI) / 180;
    return [cx + r * Math.cos(a), cy + r * Math.sin(a)];
  };
}

// A path along a straight line, for helix().
function line(x0: number, y0: number, x1: number, y1: number): Path {
  return (t) => [x0 + (x1 - x0) * t, y0 + (y1 - y0) * t];
}

// A dashed looping trail ending at (x, y), going back toward the left.
function loops(x: number, y: number, count = 3, size = 16) {
  let d = "";
  for (let i = 0; i <= count * 40; i++) {
    const t = (i / 40) * 2 * Math.PI;
    const px = x - (size * 0.9 * t - size * Math.sin(t));
    const py = y - size + size * Math.cos(t);
    d += `${i ? "L" : "M"}${px.toFixed(1)} ${py.toFixed(1)} `;
  }
  return `<path d="${d}" fill="none" stroke="black" stroke-width="1.5" stroke-dasharray="3 4"/>`;
}

// A paper plane: a message in flight.
function plane(x: number, y: number, scale = 1, angle = -10) {
  return `<g transform="translate(${x} ${y}) rotate(${angle}) scale(${scale})">
    <path d="M0 0 L-24 -9 L-15 1 Z" fill="white" stroke="black" stroke-width="1.8" stroke-linejoin="round"/>
    <path d="M0 0 L-15 1 L-19 9 Z" fill="#bbb" stroke="black" stroke-width="1.8" stroke-linejoin="round"/>
  </g>`;
}

// The little ship that carries messages between relays.
function ship(x: number, y: number, scale = 1, angle = -8) {
  return `<g transform="translate(${x} ${y}) rotate(${angle}) scale(${scale})">
    <path d="M-30 4 L-44 -6 L-26 -2" fill="#888" stroke="black" stroke-width="2" stroke-linejoin="round"/>
    <path d="M-8 -14 Q4 -30 18 -14" fill="white" stroke="black" stroke-width="2.2"/>
    <path d="M-2 -16 Q5 -25 12 -16" fill="#222"/>
    <ellipse cx="0" cy="-4" rx="30" ry="11" fill="#ddd" stroke="black" stroke-width="2.5"/>
    <path d="M-28 0 Q0 10 28 0" fill="none" stroke="black" stroke-width="2"/>
    <circle cx="-14" cy="9" r="5" fill="#666" stroke="black" stroke-width="2"/>
    <circle cx="14" cy="9" r="5" fill="#666" stroke="black" stroke-width="2"/>
    <path d="M6 -24 L10 -34" stroke="black" stroke-width="1.8"/><circle cx="10.5" cy="-35" r="2.2"/>
  </g>`;
}


// A cushion: a soft box with a seam and two tufted buttons.
function cushion(x: number, y: number, w: number, h: number, fill = "#ddd") {
  return `<g>
    <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${Math.min(w, h) / 3}" fill="${fill}" stroke="black" stroke-width="2.5"/>
    <rect x="${x + 5}" y="${y + 5}" width="${w - 10}" height="${h - 10}" rx="${Math.min(w, h) / 4}" fill="none" stroke="black" stroke-width="1" stroke-dasharray="2 3"/>
    <circle cx="${x + w / 3}" cy="${y + h / 2}" r="2"/>
    <circle cx="${x + (2 * w) / 3}" cy="${y + h / 2}" r="2"/>
  </g>`;
}

// A child at (x, y), from the shoulders up, looking toward `facing` (1 right, -1 left).
// big is the older one, with a ponytail; the small one has a cowlick.
function child(x: number, y: number, { big = true, facing = 1, lit = true } = {}) {
  const r = big ? 22 : 18;
  const skin = lit ? "white" : "#bbb";
  const hair = big
    ? `<path d="M${-r} -4 Q${-r} ${-r - 6} 0 ${-r - 4} Q${r} ${-r - 6} ${r} -4 Q${r * 0.4} ${-r * 0.7} ${-r} -4 Z" fill="#222"/>
       <path d="M${-r * facing} -6 q${-14 * facing} 8 ${-8 * facing} 26" fill="none" stroke="#222" stroke-width="7" stroke-linecap="round"/>`
    : `<path d="M${-r} -2 Q${-r} ${-r - 4} 0 ${-r - 2} Q${r} ${-r - 4} ${r} -2 Q0 ${-r * 0.6} ${-r} -2 Z" fill="#222"/>
       <path d="M0 ${-r - 2} q4 -10 10 -8" fill="none" stroke="#222" stroke-width="3" stroke-linecap="round"/>`;
  return `<g transform="translate(${x} ${y})">
    <path d="M${-r * 1.6} ${r * 2.2} Q${-r * 1.4} ${r * 0.9} 0 ${r * 0.9} Q${r * 1.4} ${r * 0.9} ${r * 1.6} ${r * 2.2} Z" fill="#888" stroke="black" stroke-width="2.5"/>
    <circle r="${r}" fill="${skin}" stroke="black" stroke-width="2.5"/>
    ${hair}
    <circle cx="${6 * facing}" cy="2" r="2.6"/><circle cx="${14 * facing}" cy="2" r="2.6"/>
    <path d="M${6 * facing} 11 q${4 * facing} 4 ${8 * facing} 0" fill="none" stroke="black" stroke-width="2"/>
  </g>`;
}

export const SCENES: Record<string, () => string> = {
  // the cushion castle in the living room, from outside
  castle: () => `
    <rect width="${W}" height="${H}" fill="#eee"/>
    <rect x="22" y="112" width="50" height="58" fill="white" stroke="black" stroke-width="2.5"/>
    <path d="M47 112 L47 170 M22 141 L72 141" stroke="black" stroke-width="2"/>
    <path d="M0 188 L300 188" stroke="black" stroke-width="2.5"/>
    <rect x="0" y="188" width="${W}" height="37" fill="#ccc"/>
    <g transform="translate(110 47) scale(0.75)">
      ${cushion(40, 70, 34, 58, "#bbb")}
      ${cushion(196, 70, 34, 58, "#bbb")}
      ${cushion(30, 126, 70, 62)}
      ${cushion(168, 126, 70, 62)}
      ${cushion(92, 96, 86, 34, "#888")}
      <path d="M100 188 L100 150 Q135 120 170 150 L170 188 Z" fill="#222" stroke="black" stroke-width="2.5"/>
      <path d="M213 70 L213 40 L236 48 L213 56" fill="white" stroke="black" stroke-width="2"/>
      <path d="M110 96 Q135 60 160 96" fill="#ddd" stroke="black" stroke-width="2.5"/>
    </g>`,

  // inside the castle: a torch, two faces
  inside: () => `
    <rect width="${W}" height="${H}" fill="#222"/>
    <path d="M108 225 L0 40 L0 0 L230 0 Z" fill="#f4f4f4"/>
    ${cushion(-20, 186, 120, 50, "#888")}
    ${cushion(200, 186, 120, 50, "#888")}
    ${child(62, 150, { big: true, facing: 1 })}
    ${child(150, 158, { big: false, facing: -1 })}
    <rect x="98" y="196" width="20" height="34" rx="3" fill="#888" stroke="black" stroke-width="2"/>
    <rect x="94" y="190" width="28" height="10" rx="2" fill="white" stroke="black" stroke-width="2"/>`,

  // the sign on the castle door
  sign: () => `
    <rect width="${W}" height="${H}" fill="#eee"/>
    ${cushion(-10, 20, 320, 220, "#ddd")}
    <g transform="rotate(-4 150 130)">
      <rect x="70" y="70" width="170" height="130" fill="white" stroke="black" stroke-width="2.5"/>
      <path d="M84 96 L226 96 M84 128 L226 128 M84 160 L226 160" stroke="#bbb" stroke-width="1.5"/>
      <text x="88" y="92" font-family="Lalezar, sans-serif" font-size="22">qah · sah</text>
      <text x="88" y="124" font-family="Lalezar, sans-serif" font-size="22">qahii · sahii</text>
      <text x="88" y="156" font-family="Lalezar, sans-serif" font-size="22">mah · bah</text>
      <path d="M150 62 L150 78" stroke="black" stroke-width="3"/><circle cx="150" cy="62" r="5" fill="#888" stroke="black" stroke-width="2"/>
    </g>`,

  sky: () => `
    <rect width="${W}" height="${H}" fill="#f4f4f4"/>
    ${stars(40, 7, "#bbb")}
    <circle cx="258" cy="40" r="14" fill="#bbb" stroke="black" stroke-width="2"/>
    <ellipse cx="258" cy="40" rx="26" ry="5" fill="none" stroke="black" stroke-width="2"/>
    ${loops(140, 196, 3, 11)}
    ${helix(arc(190, 148, 50, 150, 460), 10, 7)}
    ${ship(190, 152, 0.9, -12)}
    ${plane(286, 118, 0.9, -24)}
    ${plane(122, 118, 1.1, -14)}`,

  "sky-linked": () => `
    <rect width="${W}" height="${H}" fill="#f4f4f4"/>
    ${stars(40, 7, "#bbb")}
    <circle cx="20" cy="235" r="95" fill="#ddd" stroke="black" stroke-width="2.5"/>
    <circle cx="258" cy="48" r="16" fill="#bbb" stroke="black" stroke-width="2"/>
    <ellipse cx="258" cy="48" rx="29" ry="6" fill="none" stroke="black" stroke-width="2"/>
    ${helix(line(80, 172, 236, 66), 12, 5)}
    ${plane(165, 125, 1, -32)}`,

  alice: () => `
    <rect width="${W}" height="${H}" fill="#eee"/>
    ${stars(25, 3, "#999")}
    ${ground()}
    ${tower(215)}
    ${astronaut(110, 168, 1, { radio: true })}`,

  bob: () => `
    <rect width="${W}" height="${H}" fill="#eee"/>
    <circle cx="70" cy="50" r="22" fill="#bbb" stroke="black" stroke-width="2"/>
    <ellipse cx="70" cy="50" rx="38" ry="8" fill="none" stroke="black" stroke-width="2"/>
    ${ground("#ccc")}
    ${tower(40)}
    ${astronaut(190, 168, 1, { visor: "square", flip: true, radio: true })}`,

  radio: () => `
    <rect width="${W}" height="${H}" fill="#eee"/>
    <rect x="70" y="70" width="160" height="120" rx="10" fill="#888" stroke="black" stroke-width="3"/>
    <circle cx="125" cy="130" r="38" fill="#bbb" stroke="black" stroke-width="2.5"/>
    ${[0, 1, 2, 3, 4].map((i) => `<path d="M${97 + i * 14} 104 L${97 + i * 14} 156" stroke="black" stroke-width="2"/>`).join("")}
    <rect x="178" y="98" width="36" height="14" fill="white" stroke="black" stroke-width="2"/>
    <circle cx="186" cy="150" r="9" fill="white" stroke="black" stroke-width="2"/>
    <circle cx="210" cy="150" r="9" fill="white" stroke="black" stroke-width="2"/>
    <path d="M200 70 L230 14" stroke="black" stroke-width="3"/><circle cx="231" cy="12" r="4"/>
    <path d="M246 40 q10 14 0 28 M258 30 q16 24 0 48" fill="none" stroke="black" stroke-width="2"/>`,

  think: () => `
    <rect width="${W}" height="${H}" fill="#eee"/>
    <rect x="60" y="190" width="120" height="60" rx="30" fill="#bbb" stroke="black" stroke-width="3"/>
    <circle cx="120" cy="140" r="64" fill="white" stroke="black" stroke-width="3"/>
    <ellipse cx="133" cy="140" rx="38" ry="28" fill="#222"/>
    <path d="M116 128 q8 -6 16 0" stroke="white" stroke-width="2" fill="none"/>
    <circle cx="165" cy="200" r="15" fill="#bbb" stroke="black" stroke-width="3"/>
    <path d="M236 92 q0 -18 14 -18 q14 0 14 16 q0 10 -12 14 l0 10 M252 124 l0 3" fill="none" stroke="black" stroke-width="3" stroke-linecap="round"/>`,

  meet: () => `
    <rect width="${W}" height="${H}" fill="#eee"/>
    <circle cx="240" cy="45" r="20" fill="#bbb" stroke="black" stroke-width="2"/>
    <ellipse cx="240" cy="45" rx="34" ry="7" fill="none" stroke="black" stroke-width="2"/>
    ${ground("#ccc")}
    <path d="M20 168 L40 120 L60 168 Z" fill="#888" stroke="black" stroke-width="2"/>
    ${astronaut(120, 168, 0.9)}
    ${astronaut(185, 168, 0.9, { visor: "square", flip: true })}`,

  "meet-close": () => `
    <rect width="${W}" height="${H}" fill="#eee"/>
    ${stars(20, 11, "#999")}
    <circle cx="95" cy="140" r="62" fill="white" stroke="black" stroke-width="3"/>
    <ellipse cx="110" cy="140" rx="36" ry="26" fill="#222"/>
    <circle cx="210" cy="140" r="62" fill="white" stroke="black" stroke-width="3"/>
    <rect x="164" y="118" width="56" height="40" rx="6" fill="#222"/>`,
};

export function scene(name: string): string {
  if (!(name in SCENES)) throw new Error(`unknown scene: ${name}`);
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${name}">
    <g filter="url(#ink)">${SCENES[name]()}</g>
  </svg>`;
}
