// The drawings: one function per scene, each returning an SVG string.
//
// Everything is ink on paper: black lines, two greys for wash, and the
// #ink filter (defined in index.html) to make the lines wobble a little.

const W = 300;
const H = 225;

// Stars at the same places every time, so a redraw never jumps.
function stars(count, seed, color = "white") {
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
function astronaut(x, y, scale, { visor = "round", flip = false, radio = false } = {}) {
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

function tower(x) {
  return `<g transform="translate(${x} 0)">
    <path d="M0 168 L14 60 L28 168 M4 140 L24 140 M7 112 L21 112 M10 86 L18 86 M4 140 L21 112 M24 140 L7 112"
      fill="none" stroke="black" stroke-width="2"/>
    <circle cx="14" cy="56" r="5" fill="white" stroke="black" stroke-width="2"/>
    <path d="M24 48 q6 8 0 16 M30 42 q10 14 0 28" fill="none" stroke="black" stroke-width="1.5"/>
  </g>`;
}

const SCENES = {
  sky: () => `
    <rect width="${W}" height="${H}" fill="#111"/>
    ${stars(60, 7)}
    <circle cx="40" cy="230" r="110" fill="#888" stroke="white" stroke-width="2"/>
    <path d="M-20 170 q60 -20 120 6" stroke="#bbb" stroke-width="3" fill="none"/>
    <circle cx="245" cy="55" r="18" fill="#bbb" stroke="white" stroke-width="2"/>
    <ellipse cx="245" cy="55" rx="32" ry="7" fill="none" stroke="white" stroke-width="2"/>
    <path d="M110 135 L228 66" stroke="white" stroke-width="1.5" stroke-dasharray="3 7"/>`,

  "sky-linked": () => `
    <rect width="${W}" height="${H}" fill="#111"/>
    ${stars(60, 7)}
    <circle cx="40" cy="230" r="110" fill="#888" stroke="white" stroke-width="2"/>
    <circle cx="245" cy="55" r="18" fill="#bbb" stroke="white" stroke-width="2"/>
    <ellipse cx="245" cy="55" rx="32" ry="7" fill="none" stroke="white" stroke-width="2"/>
    <circle cx="140" cy="118" r="4" fill="white"/><circle cx="185" cy="92" r="4" fill="white"/>
    <path d="M110 135 L140 118 L185 92 L228 66" stroke="white" stroke-width="3"/>`,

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

function scene(name) {
  if (!(name in SCENES)) throw new Error(`unknown scene: ${name}`);
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${name}">
    <g filter="url(#ink)">${SCENES[name]()}</g>
  </svg>`;
}

if (typeof module !== "undefined") {
  module.exports = { SCENES, scene };
}
