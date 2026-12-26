// The two looks of the video (the page around it follows the Kalpa white look; the video keeps the old-atlas print look the
// skill made, because buyers came for it). Colours chosen for 4.5:1 text contrast on their own paper.

export const THEMES = {
  atlas: {
    paper: "#efe6d0", paper2: "#e4d6b6", sea: "#dfe7e2", seaLine: "#b9c9c4", land: "#f6efde", landEdge: "#8b7d62",
    state: "#b9a983", lake: "#cfdcd8", grid: "rgba(110,98,74,.18)", ink: "#2b241a", muted: "#6b5d45",
    accent: "#b4432a", accent2: "#2f4f8a", accent3: "#b8860b", card: "#fbf6e9", cardEdge: "#cbb98f",
    subtitle: "#fbf6e9", subtitleBg: "rgba(43,36,26,.82)", current: "#f2c14e", hatch: "rgba(255,255,255,.35)",
  },
  night: {
    paper: "#17202b", paper2: "#0f161e", sea: "#1b2734", seaLine: "#2b3b4d", land: "#2a3646", landEdge: "#8aa0b8",
    state: "#566a82", lake: "#1f2d3c", grid: "rgba(160,185,210,.12)", ink: "#eef2f6", muted: "#a9b7c6",
    accent: "#ff7a59", accent2: "#7fb2ff", accent3: "#f2c14e", card: "#223042", cardEdge: "#4a5f78",
    subtitle: "#f4f7fa", subtitleBg: "rgba(10,14,20,.78)", current: "#f2c14e", hatch: "rgba(255,255,255,.18)",
  },
};

export const FONTS = {
  sans: '"IBM Plex Sans","Noto Sans Telugu","Noto Sans Devanagari",system-ui,sans-serif',
  serif: '"MS Serif","Noto Serif",Georgia,"Noto Sans Telugu","Noto Sans Devanagari",serif',
};

export const font = (weight, px, family = "sans") => `${weight} ${Math.round(px)}px ${FONTS[family]}`;

export function colorOf(theme, c, fallback = "accent") {
  if (typeof c === "string" && /^#[0-9a-f]{6}$/i.test(c)) return c;
  return theme[c] || theme[fallback];
}

// Deterministic speckle so every export of a story looks the same (mulberry32 PRNG, seeded).
export function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Paper grain drawn once per size into a canvas made by `make(w, h)`; reused for every frame.
export function paperTexture(make, w, h, theme, seed = 7) {
  const c = make(w, h), g = c.getContext("2d"), r = rng(seed);
  const grad = g.createRadialGradient(w / 2, h / 2, Math.min(w, h) * 0.2, w / 2, h / 2, Math.max(w, h) * 0.75);
  grad.addColorStop(0, theme.paper);
  grad.addColorStop(1, theme.paper2);
  g.fillStyle = grad;
  g.fillRect(0, 0, w, h);
  const n = Math.round((w * h) / 900);
  for (let i = 0; i < n; i++) {
    g.fillStyle = r() < 0.5 ? "rgba(0,0,0,.035)" : "rgba(255,255,255,.05)";
    g.fillRect(r() * w, r() * h, 1 + r() * 2, 1 + r() * 2);
  }
  return c;
}
