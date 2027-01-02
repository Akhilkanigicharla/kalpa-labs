// The place box: type, then pick from the list. Finds places as you type and turns the one picked into a stop.
import { on, text } from "../../ui/dom.js";
import { country } from "../flags.js";
import { coords } from "../model.js";
import { app, trip } from "./ctx.js";
import { listbox } from "./listbox.js";

const near = () => {
  const s = trip().stops;
  return s.length ? [s[s.length - 1].lng, s[s.length - 1].lat] : null;
};
export const toStop = (r) => ({ name: r.name, lng: r.lng, lat: r.lat, cc: r.cc || "" });

// Best match for a pasted name: the whole text, then the part before the first comma.
export async function best(q, from) {
  const c = coords(q);
  if (c.lat !== undefined) return toStop(c);
  for (const s of [q, q.split(",")[0]]) {
    const r = (await app.find(s, { near: from, limit: 1 }))[0];
    if (r) return toStop(r);
  }
  return null;
}

// What was typed as places: a point like "17.36, 78.47", or a search.
async function lookUp(q) {
  const c = coords(q);
  return c.lat !== undefined ? [{ ...c, cc: "", also: "", region: "" }] : app.find(q, { near: near() });
}
const lineOf = (r) => ({
  name: r.name,
  note: [r.also, r.region !== r.name ? r.region : "", country(r.cc)].filter(Boolean).join(" · ") || "Point on the map",
});

export function finder(input, list, status, onPick) {
  let rows = [],
    run = 0,
    timer = 0;
  const say = (words, state) => {
    text(status, words);
    if (state) status.dataset.state = state;
    else delete status.dataset.state;
  };
  const box = listbox(input, list, {
    onPick(i) {
      run++;
      input.value = "";
      say("");
      onPick(toStop(rows[i]));
    },
    onAsk: look,
  });
  async function look() {
    const q = input.value.trim(),
      my = ++run;
    rows = [];
    if (q.length < 2) {
      box.fill([]);
      say("");
      return;
    }
    say("Searching…", "busy");
    try {
      const found = await lookUp(q);
      if (my !== run) return;
      rows = found;
      box.fill(rows.map(lineOf));
      say(rows.length ? "" : "No place found. Check the spelling, or paste a point like 17.36, 78.47.");
    } catch {
      if (my !== run) return;
      box.fill([]);
      say("The place list did not load. Check your connection and type again.", "error");
    }
  }
  on(input, "input", () => {
    clearTimeout(timer);
    timer = setTimeout(look, 140);
  });
  on(input, "focus", () => {
    if (rows.length && input.value.trim().length > 1) box.open(true);
  });
}
