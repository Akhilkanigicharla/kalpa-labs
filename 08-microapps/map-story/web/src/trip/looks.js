// Names and colours of map looks and lines, kept apart from the 3D code so forms and tests stay light.
export const LINES = Object.freeze({
  electric: { label: "Electric", colors: ["#19e3ff", "#2f7bff", "#8a4dff"] },
  sunrise: { label: "Sunrise", colors: ["#ffd84d", "#ff8a3d", "#ff3d77"] },
  lagoon: { label: "Lagoon", colors: ["#b8ff5a", "#24d6a0", "#0fa3d8"] },
  rose: { label: "Rose", colors: ["#ffb3d1", "#ff5fa2", "#c13bff"] },
  flame: { label: "Flame", colors: ["#fff07a", "#ff5c2b", "#d3122e"] },
  white: { label: "White", colors: ["#ffffff", "#ffffff", "#ffffff"] },
});
// grade = [saturation, contrast, brightness, tint strength]
export const MAP_LOOKS = Object.freeze({
  natural: { label: "Natural", grade: [1.12, 1.05, 1.07, 0], tint: [1, 1, 1], haze: [0.62, 0.78, 0.95] },
  vivid: { label: "Vivid", grade: [1.42, 1.1, 1.12, 0], tint: [1, 1, 1], haze: [0.6, 0.8, 1] },
  dusk: { label: "Dusk", grade: [0.85, 1.05, 0.62, 1], tint: [1.12, 0.86, 1.02], haze: [0.95, 0.55, 0.42] },
  night: { label: "Night", grade: [0.45, 1.08, 0.42, 1], tint: [0.62, 0.82, 1.35], haze: [0.2, 0.36, 0.72] },
  paper: { label: "Soft paper", grade: [0.22, 0.72, 1.22, 1], tint: [1.05, 0.98, 0.84], haze: [0.96, 0.92, 0.82] },
});
export const LOOKS = { looks: MAP_LOOKS, lines: LINES };
