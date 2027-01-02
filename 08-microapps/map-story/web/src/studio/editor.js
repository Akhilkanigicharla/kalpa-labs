// Scene editor: the fields for one scene, highlights, pins, routes and live World Bank figures.

import { INDICATORS, fetchLive, liveChoropleth, liveNumber } from "../data/live.js";
import { insertScene, removeScene } from "../state/history.js";
import { LIMITS, SAFE_CPS, newId } from "../story/schema.js";
import { $, clear, clone, on, show, text, toast } from "../ui/dom.js";
import { joinView, parseSpec, specText, splitView } from "../ui/view-spec.js";
import { app, edit, editScene, scene, story } from "./ctx.js";
import { isWaiting } from "./places.js";
import { select, undo } from "./preview.js";

export function fillEditor() {
  const s = scene(), i = app.sel, v = splitView(s.view);
  text($("ms-scene-legend"), `Scene ${i + 1} of ${story().scenes.length}`);
  $("f-view").value = v.toText; $("f-fly").checked = v.fly; show($("f-fly-box"), v.fly); $("f-from").value = v.fromText;
  for (const id of ["f-view", "f-from"]) setErr(id, "");
  $("f-dur").value = s.duration; $("f-dur-r").value = s.duration;
  $("f-sub").value = s.subtitle || "";
  $("f-card").value = (s.card && s.card.text) || ""; $("f-card-pos").value = (s.card && s.card.pos) || "top";
  $("f-num").value = (s.number && s.number.value) || ""; $("f-num-label").value = (s.number && s.number.label) || "";
  if (s.number && s.number.live) { $("f-live-ind").value = s.number.live.ind; const c = app.world.region(s.number.live.iso); $("f-live-iso").value = c ? c.name : s.number.live.iso; liveStatus("f-live-status", "ok", liveCredit(s.number.live.ind, s.number.live.year)); }
  else liveStatus("f-live-status", "", "");
  $("f-stamp").value = (s.stamp && s.stamp.text) || ""; $("f-stamp-small").value = (s.stamp && s.stamp.small) || "";
  const ch = s.choropleth && Object.keys(s.choropleth.values || {}).length ? s.choropleth : null;
  if (ch) { $("f-ch-ind").value = ch.ind; liveStatus("f-ch-status", "ok", liveCredit(ch.ind, ch.year)); } else liveStatus("f-ch-status", "", "");
  show($("f-ch-clear"), !!ch);
  $("f-del").disabled = story().scenes.length <= 1;
  $("f-dup").disabled = story().scenes.length >= LIMITS.scenes;
  $("ms-add-scene").disabled = story().scenes.length >= LIMITS.scenes;
  setErr("f-hl", "");
  renderHighlights(); renderPins(); renderRoutes(); updateSceneMeta();
}
export function updateSceneMeta() {
  const s = scene(), n = (s.subtitle || "").length;
  text($("f-sub-count"), `${n} / ${LIMITS.subtitle}`);
  const cps = n / s.duration;
  text($("f-sub-warn"), n && cps > SAFE_CPS ? `Fast to read (${Math.round(cps)} letters a second). Make the scene about ${Math.min(LIMITS.maxDur, Math.ceil((n / SAFE_CPS) * 10) / 10)} s long, or use fewer words.` : "");
  text($("b-hl"), (s.highlight || []).length || ""); text($("b-pins"), (s.pins || []).length || ""); text($("b-routes"), (s.routes || []).length || "");
}
export function setErr(id, msg) {
  const el = $(id + "-err"), input = $(id === "f-hl" ? "f-hl-new" : id);
  if (el) text(el, msg);
  if (input) { if (msg) input.setAttribute("aria-invalid", "true"); else input.removeAttribute("aria-invalid"); }
}
export function placeMessage(name, kind = "view") {
  const t = String(name || "").trim();
  if (!t) return "";
  const ok = kind === "region" ? app.world.region(t) : kind === "place" ? app.world.place(parseSpec(t)) : app.world.view(parseSpec(t));
  if (ok) return "";
  const lost = kind === "region" ? t : t.split(" + ").find((n) => !app.world.knows(n)) || t, sug = app.world.suggest(lost);
  if (kind !== "region" && isWaiting(lost)) return `Looking for "${lost.slice(0, 40)}"…`;
  return `We can't find "${lost.slice(0, 40)}".` + (sug.length ? ` Did you mean ${sug.join(", ")}?` : " Check the spelling, or add the country after a comma.");
}

// The big place list has answered: look again at every box that showed a message.
export function recheck() {
  for (const id of ["f-view", "f-from"]) if ($(id + "-err").textContent) setErr(id, placeMessage($(id).value));
  for (const li of [...$("ms-pins").children, ...$("ms-routes").children]) if (li.recheck) li.recheck();
}
export function bindScene() {
  on($("f-view"), "input", (e) => editScene((s) => { const v = splitView(s.view); return { ...s, view: joinView({ ...v, to: parseSpec(e.target.value, v.to) }) }; }, "view"));
  on($("f-from"), "input", (e) => editScene((s) => { const v = splitView(s.view); return { ...s, view: joinView({ ...v, from: parseSpec(e.target.value, v.from) }) }; }, "from"));
  on($("f-view"), "blur", (e) => setErr("f-view", placeMessage(e.target.value)));
  on($("f-from"), "blur", (e) => setErr("f-from", placeMessage(e.target.value)));
  on($("f-fly"), "change", (e) => {
    const fly = e.target.checked;
    show($("f-fly-box"), fly);
    editScene((s) => {
      const v = splitView(s.view);
      const prev = app.sel > 0 ? splitView(story().scenes[app.sel - 1].view).to : "world";
      return { ...s, view: joinView({ fly, to: v.to, from: fly ? prev : null }) };
    });
    $("f-from").value = fly ? specText(splitView(scene().view).from) : "";
  });
  const dur = (v) => editScene((s) => ({ ...s, duration: Math.round(Number(v) * 10) / 10 || s.duration }), "duration");
  on($("f-dur"), "input", (e) => { if (e.target.value !== "") { dur(e.target.value); $("f-dur-r").value = scene().duration; } });
  on($("f-dur"), "change", (e) => { e.target.value = scene().duration; });
  on($("f-dur-r"), "input", (e) => { dur(e.target.value); $("f-dur").value = scene().duration; });
  on($("f-sub"), "input", (e) => editScene((s) => ({ ...s, subtitle: e.target.value }), "subtitle"));
  const card = () => editScene((s) => { const t = $("f-card").value; const o = { ...s }; if (t.trim()) o.card = { ...(s.card || { at: 0.3 }), text: t, pos: $("f-card-pos").value }; else delete o.card; return o; }, "card");
  on($("f-card"), "input", card); on($("f-card-pos"), "change", card);
  const num = () => editScene((s) => { const v = $("f-num").value; const o = { ...s }; if (v.trim()) { o.number = { ...(s.number || { at: 0.4, pos: "center" }), value: v, label: $("f-num-label").value }; delete o.number.live; } else delete o.number; return o; }, "number");
  on($("f-num"), "input", () => { num(); liveStatus("f-live-status", "", ""); });
  on($("f-num-label"), "input", () => editScene((s) => (s.number ? { ...s, number: { ...s.number, label: $("f-num-label").value } } : s), "numlabel"));
  const stamp = () => editScene((s) => { const t = $("f-stamp").value; const o = { ...s }; if (t.trim()) o.stamp = { ...(s.stamp || { at: 0.6, pos: "top-right" }), text: t, small: $("f-stamp-small").value }; else delete o.stamp; return o; }, "stamp");
  on($("f-stamp"), "input", stamp); on($("f-stamp-small"), "input", stamp);

  const addHl = () => {
    const name = $("f-hl-new").value.trim();
    if (!name) return setErr("f-hl", "Type a country or an Indian state.");
    const r = app.world.region(name);
    if (!r) return setErr("f-hl", placeMessage(name, "region"));
    if ((scene().highlight || []).length >= LIMITS.highlights) return setErr("f-hl", `Up to ${LIMITS.highlights} places a scene.`);
    setErr("f-hl", "");
    editScene((s) => ({ ...s, highlight: [...(s.highlight || []), { region: r.name, at: 0.6 + 0.25 * (s.highlight || []).length }] }));
    $("f-hl-new").value = "";
    renderHighlights();
  };
  on($("f-hl-add"), "click", addHl);
  on($("f-hl-new"), "keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); addHl(); } });
  on($("f-pin-add"), "click", () => {
    if ((scene().pins || []).length >= LIMITS.pins) return toast(`Up to ${LIMITS.pins} pins a scene.`);
    const near = splitView(scene().view).toText.split(" + ")[0] || "Delhi";
    editScene((s) => ({ ...s, pins: [...(s.pins || []), { place: app.world.place(near) ? near : "Delhi", at: 0.4 }] }));
    renderPins();
    const rows = $("ms-pins").children; rows[rows.length - 1].querySelector(".p-place").select();
  });
  on($("f-route-add"), "click", () => {
    if ((scene().routes || []).length >= LIMITS.routes) return toast(`Up to ${LIMITS.routes} routes a scene.`);
    editScene((s) => ({ ...s, routes: [...(s.routes || []), { from: "Delhi", to: "Mumbai", at: 0.5, dur: Math.max(1, s.duration - 1.2), mode: "line" }] }));
    renderRoutes();
    const rows = $("ms-routes").children; rows[rows.length - 1].querySelector(".r-from").select();
  });

  on($("f-live-get"), "click", getLiveNumber);
  on($("f-ch-get"), "click", getChoropleth);
  on($("f-ch-clear"), "click", () => { editScene((s) => { const o = { ...s }; delete o.choropleth; return o; }); fillEditor(); toast("Colours removed.", { action: "Undo", onAction: undo }); });
  on($("f-dup"), "click", () => {
    const copy = { ...JSON.parse(JSON.stringify(scene())), id: newId() };
    app.sel += 1;
    edit((st) => insertScene(st, app.sel, copy));
    select(app.sel);
    toast("Scene copied.");
  });
  on($("f-del"), "click", () => {
    const i = app.sel;
    edit((st) => removeScene(st, i));
    select(Math.min(i, story().scenes.length - 1));
    toast(`Scene ${i + 1} deleted.`, { action: "Undo", onAction: undo });
  });
}

export function renderHighlights() {
  const ul = clear($("ms-hl"));
  (scene().highlight || []).forEach((h, k) => {
    const li = clone("t-hl"), sel = li.querySelector(".item-color");
    text(li.querySelector(".item-name"), h.region);
    sel.value = typeof h.color === "string" && ["accent", "accent2", "accent3"].includes(h.color) ? h.color : "accent";
    sel.setAttribute("aria-label", `Colour for ${h.region}`);
    on(sel, "change", () => editScene((s) => ({ ...s, highlight: s.highlight.map((x, j) => (j === k ? { ...x, color: sel.value } : x)) })));
    const del = li.querySelector(".item-del");
    del.setAttribute("aria-label", `Stop lighting up ${h.region}`);
    on(del, "click", () => { editScene((s) => ({ ...s, highlight: s.highlight.filter((_, j) => j !== k) })); renderHighlights(); $("f-hl-new").focus(); });
    ul.appendChild(li);
  });
}
export function renderPins() {
  const ul = clear($("ms-pins"));
  (scene().pins || []).forEach((p, k) => {
    const li = clone("t-pin"), place = li.querySelector(".p-place"), label = li.querySelector(".p-label"), err = li.querySelector(".p-err");
    place.value = specText(p.place); label.value = p.label || "";
    const upd = (patch, key) => editScene((s) => ({ ...s, pins: s.pins.map((x, j) => (j === k ? { ...x, ...patch } : x)) }), key + k);
    on(place, "input", () => upd({ place: parseSpec(place.value, p.place) }, "pinplace"));
    const check = () => { const m = placeMessage(place.value, "place"); text(err, m); m ? place.setAttribute("aria-invalid", "true") : place.removeAttribute("aria-invalid"); };
    on(place, "blur", check);
    li.recheck = () => err.textContent && check();
    on(label, "input", () => upd({ label: label.value || undefined }, "pinlabel"));
    const del = li.querySelector(".item-del");
    on(del, "click", () => { editScene((s) => ({ ...s, pins: s.pins.filter((_, j) => j !== k) })); renderPins(); $("f-pin-add").focus(); });
    ul.appendChild(li);
  });
}
export function renderRoutes() {
  const ul = clear($("ms-routes"));
  (scene().routes || []).forEach((r, k) => {
    const li = clone("t-route"), from = li.querySelector(".r-from"), to = li.querySelector(".r-to"), mode = li.querySelector(".r-mode"), label = li.querySelector(".r-label"), km = li.querySelector(".r-km"), err = li.querySelector(".r-err");
    from.value = specText(r.from); to.value = specText(r.to); mode.value = r.mode || "line"; label.value = r.label || ""; km.checked = !!r.distance;
    const upd = (patch, key) => editScene((s) => ({ ...s, routes: s.routes.map((x, j) => (j === k ? { ...x, ...patch } : x)) }), key ? key + k : null);
    on(from, "input", () => upd({ from: parseSpec(from.value, r.from) }, "rfrom"));
    on(to, "input", () => upd({ to: parseSpec(to.value, r.to) }, "rto"));
    const check = () => { const m = placeMessage(from.value, "place") || placeMessage(to.value, "place"); text(err, m); };
    on(from, "blur", check); on(to, "blur", check);
    li.recheck = () => err.textContent && check();
    on(mode, "change", () => upd({ mode: mode.value }));
    on(label, "input", () => upd({ label: label.value || undefined }, "rlabel"));
    on(km, "change", () => upd({ distance: km.checked ? "km" : undefined }));
    on(li.querySelector(".item-del"), "click", () => { editScene((s) => ({ ...s, routes: s.routes.filter((_, j) => j !== k) })); renderRoutes(); $("f-route-add").focus(); });
    ul.appendChild(li);
  });
}

// ---------- live data ----------
export const liveCredit = (ind, year) => `${(INDICATORS.find((x) => x.id === ind) || { label: "" }).label}: World Bank${year ? ", " + year : ""}. The source goes into the video's credit line.`;
export function liveStatus(id, state, msg) { const el = $(id); el.dataset.state = state; text(el, msg); }
export async function getLiveNumber() {
  const name = $("f-live-iso").value.trim(), r = app.world.region(name);
  if (!r || r.kind !== "country") return liveStatus("f-live-status", "error", name ? placeMessage(name, "region") || "Pick a country (not a state or city)." : "Type a country first.");
  const btn = $("f-live-get"), ind = $("f-live-ind").value, at = app.sel;
  btn.disabled = true;
  liveStatus("f-live-status", "busy", "Getting the latest figure…");
  const res = await fetchLive(ind, r.iso);
  btn.disabled = false;
  if (!res.ok) return liveStatus("f-live-status", "error", res.error);
  app.sel = at;
  editScene((s) => ({ ...s, number: liveNumber(s.number, res.data, { numfmt: story().numfmt, lang: story().lang }) }));
  fillEditor();
  liveStatus("f-live-status", "ok", (res.data.stale ? "Showing the last saved figure (the World Bank is not answering). " : "") + liveCredit(ind, res.data.y));
}
export async function getChoropleth() {
  const btn = $("f-ch-get"), ind = $("f-ch-ind").value, at = app.sel;
  btn.disabled = true;
  liveStatus("f-ch-status", "busy", "Getting figures for every country…");
  const res = await fetchLive(ind, "ALL");
  btn.disabled = false;
  if (!res.ok) return liveStatus("f-ch-status", "error", res.error);
  const ch = liveChoropleth(res.data);
  if (!Object.keys(ch.values).length) return liveStatus("f-ch-status", "error", "No figures came back for that data set.");
  app.sel = at;
  editScene((s) => ({ ...s, choropleth: ch }));
  fillEditor();
}
