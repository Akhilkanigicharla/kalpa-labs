// The list of things to check under the preview: names we can't find, with the likely ones to tap, and subtitles that run too fast.
import { keyOf } from "../story/names.js";
import { warnings } from "../story/schema.js";
import { $, clear, on } from "../ui/dom.js";
import { app, story } from "./ctx.js";
import { answers, choosePlace, isWaiting, renamePlace } from "./places.js";
import { select, tab } from "./preview.js";

const FIELD = { view: "f-view", highlight: "f-hl-new", pins: "s-pins", routes: "s-routes", subtitle: "f-sub", duration: "f-dur" };
function goTo(it) {
  tab("scenes");
  select(it.scene);
  const el = FIELD[it.field] && $(FIELD[it.field]);
  if (!el) return;
  if (el.tagName === "DETAILS") el.open = true;
  (el.tagName === "DETAILS" ? el.querySelector("input,button") : el).focus();
}
function button(words, act, label) {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "btn";
  b.textContent = words;
  if (label) b.setAttribute("aria-label", label);
  on(b, "click", act);
  return b;
}
const inScenes = (it) => (it.scene < 0 ? "" : it.scenes && it.scenes.length > 1 ? `Scenes ${it.scenes.map((i) => i + 1).join(", ")}: ` : `Scene ${it.scene + 1}: `);
const full = (p) => [p.n, p.note].filter(Boolean).join(", ");

function row(cls, words, buttons) {
  const li = document.createElement("li"), span = document.createElement("span");
  if (cls) li.className = cls;
  span.textContent = words;
  li.append(span, ...buttons);
  return li;
}
// A name the map doesn't know: being looked up, or offered as the names closest to it.
function unknown(it) {
  if (it.field !== "highlight" && isWaiting(it.name)) return row("busy", `Looking for "${it.name}"…`, []);
  const near = it.field === "highlight" ? [] : [...((answers.get(keyOf(it.name)) || {}).close || []), ...it.close.map((n) => ({ n }))];
  const picks = [...new Map(near.map((p) => [keyOf(p.n), p])).values()].slice(0, 3), fix = button("Fix", () => goTo(it), `Go to scene ${it.scene + 1}`);
  if (!picks.length) return row("bad", inScenes(it) + it.msg, [fix]);
  return row("bad", `${inScenes(it)}We can't find "${it.name}". Did you mean:`, [...picks.map((p) => button(full(p), () => renamePlace(it.name, p), `Use ${full(p)} instead of ${it.name}`)), fix]);
}
// A name that more than one well-known place has: say which one we took, once, and offer the others.
function namesakes() {
  return Object.entries(story().places || {}).filter(([k, p]) => !p.ok && ((answers.get(k) || {}).others || []).length)
    .map(([k, p]) => row("", `"${p.n}" is the one in ${p.note}. Did you mean another?`,
      [...answers.get(k).others.map((o) => button(o.note || o.n, () => choosePlace(k, o), `Use ${full(o)}`)), button("Keep", () => choosePlace(k, p), `Keep ${full(p)}`)]));
}
export function renderIssues() {
  const ul = clear($("ms-issues")),
    slow = warnings(story()).map((it) => row("", inScenes(it) + it.msg, it.scene >= 0 ? [button("Fix", () => goTo(it), `Go to scene ${it.scene + 1}`)] : []));
  ul.append(...[...app.compiled.issues.map(unknown), ...namesakes(), ...slow].slice(0, 12));
}
