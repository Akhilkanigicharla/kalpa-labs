// Shared state of the studio page: the app record, the preview canvas, the story being edited and the edit helpers.

import { clean } from "../story/schema.js";
import { $ } from "../ui/dom.js";

export const LAST = "kalpa-mapstory-last";
export const app = { world: null, store: null, hist: null, autosave: null, id: null, sel: 0, t: 0, playing: false, loop: true,
  compiled: null, pro: { pro: false, why: "none" }, render: null, raf: 0, exporting: null, dlUrl: null };
export const canvas = $("ms-canvas"), stage = $("ms-stage");
export const ls = { get: (k) => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* blocked */ } } };
export const story = () => app.hist.get();
export const scene = () => story().scenes[Math.min(app.sel, story().scenes.length - 1)];
export const pid = () => "p" + Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
export const edit = (fn, key = null) => app.hist.apply((st) => { const n = fn(st); return n === st ? st : clean(n); }, key);
export const editScene = (fn, key) => edit((st) => {
  const i = Math.min(app.sel, st.scenes.length - 1), cur = st.scenes[i], next = fn({ ...cur });
  return next === cur ? st : { ...st, scenes: st.scenes.map((s, j) => (j === i ? next : s)) };
}, key ? `${key}:${app.sel}` : null);
