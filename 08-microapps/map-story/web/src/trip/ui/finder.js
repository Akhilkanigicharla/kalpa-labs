// The place box: type, pick from a list (arrow keys, Enter, Escape or a tap). WAI-ARIA combobox with list autocomplete.
import { clear, on, text } from "../../ui/dom.js";
import { country } from "../flags.js";
import { coords } from "../model.js";
import { app, trip } from "./ctx.js";

let n = 0;
const near = () => { const s = trip().stops; return s.length ? [s[s.length - 1].lng, s[s.length - 1].lat] : null; };
export const toStop = (r) => ({ name: r.name, lng: r.lng, lat: r.lat, cc: r.cc || "" });

// Best match for a pasted name: the whole text, then the part before the first comma.
export async function best(q, from) { const c = coords(q); if (c.lat !== undefined) return toStop(c); for (const s of [q, q.split(",")[0]]) { const r = (await app.find(s, { near: from, limit: 1 }))[0]; if (r) return toStop(r); } return null; }

export function finder(input, list, status, onPick) {
  const id = list.id || `pl${++n}`; let rows = [], at = -1, run = 0, timer = 0;
  list.id = id; Object.entries({ role: "combobox", "aria-autocomplete": "list", "aria-expanded": "false", "aria-controls": id, autocomplete: "off", autocapitalize: "words", spellcheck: "false", enterkeyhint: "search" }).forEach(([k, v]) => input.setAttribute(k, v)); list.setAttribute("role", "listbox");
  const open = (yes) => { list.hidden = !yes; input.setAttribute("aria-expanded", String(yes)); if (!yes) { at = -1; input.removeAttribute("aria-activedescendant"); } };
  const mark = (i) => { at = i; [...list.children].forEach((li, j) => li.setAttribute("aria-selected", String(j === i))); if (i >= 0) { input.setAttribute("aria-activedescendant", `${id}-${i}`); list.children[i].scrollIntoView({ block: "nearest" }); } };
  const choose = (i) => { const r = rows[i]; if (!r) return; run++; open(false); input.value = ""; text(status, ""); onPick(toStop(r)); };
  async function look() {
    const q = input.value.trim(), my = ++run; if (q.length < 2) { rows = []; open(false); text(status, ""); return; }
    text(status, "Searching…"); status.dataset.state = "busy";
    try {
      const c = coords(q); rows = c.lat !== undefined ? [{ ...c, cc: "", also: "", region: "" }] : await app.find(q, { near: near() });
      if (my !== run) return;
      clear(list); rows.forEach((r, i) => { const li = document.createElement("li"), b = document.createElement("b"), s = document.createElement("small"); li.id = `${id}-${i}`; li.setAttribute("role", "option"); b.textContent = r.name; s.textContent = [r.also, r.region !== r.name ? r.region : "", country(r.cc)].filter(Boolean).join(" · ") || "Point on the map"; li.append(b, s); li.addEventListener("pointerdown", (e) => e.preventDefault()); li.addEventListener("click", () => choose(i)); list.appendChild(li); });
      open(rows.length > 0); if (rows.length) mark(0); delete status.dataset.state;
      text(status, rows.length ? "" : "No place found. Check the spelling, or paste a point like 17.36, 78.47.");
    } catch { if (my !== run) return; status.dataset.state = "error"; rows = []; open(false); text(status, "The place list did not load. Check your connection and type again."); }
  }
  on(input, "input", () => { clearTimeout(timer); timer = setTimeout(look, 140); });
  on(input, "keydown", (e) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { if (list.hidden) { look(); return; } e.preventDefault(); mark((at + (e.key === "ArrowDown" ? 1 : -1) + rows.length) % rows.length); }
    else if (e.key === "Enter") { e.preventDefault(); if (!list.hidden && at >= 0) choose(at); else look(); }
    else if (e.key === "Escape" && !list.hidden) { e.preventDefault(); e.stopPropagation(); open(false); }
  });
  on(input, "blur", () => setTimeout(() => open(false), 120));
  on(input, "focus", () => { if (rows.length && input.value.trim().length > 1) open(true); });
}
