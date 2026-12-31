// Route tab: the list of stops with a vehicle between each pair, add / move / remove / rename, paste a list, GPX, photos.
import { VEHICLES } from "../vehicle-list.js";
import { MAX_STOPS, addStop, backHome, moveStop, parseGpx, parsePaste, removeStop, setStop, tripFromHome, newId } from "../model.js";
import { NOTES } from "../legs.js";
import { distance } from "../overlay.js";
import { country } from "../flags.js";
import { $, clear, clone, on, option, show, text, toast } from "../../ui/dom.js";
import { best, finder } from "./finder.js";
import { showStop } from "./preview.js";
import { app, edit, history, trip } from "./ctx.js";

const undo = (msg) => toast(msg, { action: "Undo", onAction: () => history.undo() });
const unit = () => (trip().unit === "mi" ? "mi" : "km");
let openId = null; // the stop whose details are open

export function fillRoute() {
  const t = trip(), box = $("t-stops"), keep = document.activeElement && box.contains(document.activeElement) ? document.activeElement.dataset.k : null;
  if (keep && document.activeElement.tagName === "INPUT") { fillNotes(); return; } // don't rebuild a field while it is typed in
  clear(box);
  t.stops.forEach((s, i) => {
    if (i) box.appendChild(s.jump ? jumpRow() : legRow(s, i));
    const li = clone("tpl-stop"), q = (c) => li.querySelector(c), last = t.stops.length - 1;
    text(q(".st-n"), i === 0 ? "A" : String(i + 1)); text(q(".st-name"), s.name); text(q(".st-cc"), i === 0 ? `Start · ${country(s.cc) || "your point"}` : i === last ? `End · ${country(s.cc) || "your point"}` : country(s.cc) || "Your point");
    q(".st-pick").setAttribute("aria-expanded", String(openId === s.id)); q(".st-pick").dataset.k = `p${s.id}`;
    on(q(".st-pick"), "click", () => { openId = openId === s.id ? null : s.id; fillRoute(); showStop(i); });
    for (const [c, d, label] of [[".st-up", -1, "up"], [".st-down", 1, "down"]]) { const b = q(c); b.disabled = i + d < 0 || i + d > last; b.setAttribute("aria-label", `Move ${s.name} ${label}`); b.dataset.k = c + s.id; on(b, "click", () => edit((x) => moveStop(x, i, i + d))); }
    q(".st-del").setAttribute("aria-label", `Remove ${s.name}`); on(q(".st-del"), "click", () => { edit((x) => removeStop(x, i)); undo(`${s.name} removed.`); });
    const d = q(".st-more"); show(d, openId === s.id);
    if (openId === s.id) more(d, s, i);
    box.appendChild(li);
  });
  const has = t.stops.length; show($("t-first"), !has); show($("t-after"), has > 0); $("t-home").disabled = has < 2 || has >= MAX_STOPS; $("t-trip").disabled = has < 2 || has >= MAX_STOPS;
  if (has) text($("t-home-l"), `Back to ${t.stops[0].name}`);
  $("t-find").placeholder = !has ? "Start: type a city, town or village" : has === 1 ? "End: where are you going?" : "Next stop";
  text($("t-find-l"), !has ? "Where does the trip start?" : has === 1 ? "Where does it end?" : "Add another stop");
  $("t-find").disabled = has >= MAX_STOPS;
  if (keep) { const b = [...box.querySelectorAll("[data-k]")].find((e) => e.dataset.k === keep); if (b && !b.disabled) b.focus(); }
  fillNotes();
}
function jumpRow() { const li = document.createElement("li"); li.className = "leg jump"; li.textContent = "New trip starts here"; return li; }
function legRow(s, i) {
  const li = clone("tpl-leg"), sel = li.querySelector("select"), id = `by-${s.id}`; sel.id = id; sel.dataset.k = id; li.dataset.leg = i - 1; li.querySelector("label").htmlFor = id;
  text(li.querySelector("label"), `How do you get to ${s.name}?`);
  for (const [k, v] of Object.entries(VEHICLES)) sel.appendChild(option(k, v.label)); sel.value = s.by;
  on(sel, "change", () => edit((t) => setStop(t, i, { by: sel.value, color: undefined }))); return li;
}
// Distances and "no road" notes, filled in as each leg is worked out.
export function fillNotes() {
  let total = 0; const t = trip();
  for (const li of $("t-stops").querySelectorAll("[data-leg]")) {
    const l = app.legs[+li.dataset.leg], d = li.querySelector(".leg-km"), n = li.querySelector(".leg-note");
    if (!l || l.stale) { text(d, "Finding the way…"); d.dataset.busy = ""; text(n, ""); continue; }
    delete d.dataset.busy; text(d, `${distance(l.km ?? l.line.length, t.unit)} ${unit()}`); text(n, NOTES[l.note] || "");
  }
  for (const l of app.legs) if (l && !l.stale) total += l.km ?? l.line.length;
  text($("t-total"), t.stops.length > 1 && total ? `${t.stops.length} stops · ${distance(total, t.unit)} ${unit()}${app.plan ? ` · ${Math.round(app.plan.total)} second video` : ""}` : "");
}
function more(d, s, i) {
  const q = (c) => d.querySelector(c), name = q(".m-name"), km = q(".m-km"), leg = app.legs[i - 1];
  for (const [el, c] of [[name, "nm"], [km, "km"], [q(".m-photo"), "ph"], [q(".m-gpx"), "gx"]]) { el.id = `${c}-${s.id}`; el.dataset.k = el.id; el.closest(".field").querySelector("label").htmlFor = el.id; }
  name.value = s.name; on(name, "input", () => edit((t) => setStop(t, i, { name: name.value }), `n${s.id}`)); on(name, "change", () => setTimeout(fillRoute));
  show(q(".m-leg"), i > 0 && !s.jump); if (i > 0) { km.value = s.km ?? ""; km.placeholder = leg ? String(Math.round(leg.line.length)) : ""; on(km, "change", () => edit((t) => setStop(t, i, { km: km.value === "" ? undefined : km.value }))); }
  show(q(".m-photo-x"), !!s.photo); on(q(".m-photo-x"), "click", () => { edit((t) => setStop(t, i, { photo: undefined })); undo("Photo removed."); });
  on(q(".m-photo"), "change", async (e) => { const f = e.target.files[0]; if (!f) return; const id = await addPhoto(f); if (id) edit((t) => setStop(t, t.stops.findIndex((x) => x.id === s.id), { photo: id })); });
  on(q(".m-gpx"), "change", async (e) => { const f = e.target.files[0]; if (!f) return; const track = f.size < 20e6 ? parseGpx(await f.text()) : null; if (!track) { toast("That file has no track in it. Pick a .gpx file from your watch, phone or Strava."); return; } edit((t) => setStop(t, i, { track })); toast("Your track is on the map."); });
}
// Photos are shrunk on the device and kept with the trip in this browser. They are never uploaded.
export async function addPhoto(file) {
  try {
    const bmp = await createImageBitmap(file, { imageOrientation: "from-image" }), k = Math.min(1, 1280 / Math.max(bmp.width, bmp.height)), c = document.createElement("canvas"); c.width = Math.round(bmp.width * k); c.height = Math.round(bmp.height * k); c.getContext("2d").drawImage(bmp, 0, 0, c.width, c.height); bmp.close();
    const id = `p${newId()}`; app.photos.set(id, c); const blob = await new Promise((ok) => c.toBlob(ok, "image/jpeg", 0.86)); await app.store.put({ id, photo: blob }); return id;
  } catch { toast(/hei[cf]/i.test(`${file.type} ${file.name}`) ? "That is an iPhone HEIC photo, which this browser can't open. Save it as a JPG first, or pick a screenshot of it." : "This phone can't open that picture here. Try a JPG or a screenshot of it."); return null; }
}
export async function loadPhotos(t) { for (const s of t.stops) if (s.photo && !app.photos.has(s.photo)) try { const r = await app.store.get(s.photo); if (r && r.photo) app.photos.set(s.photo, await createImageBitmap(r.photo)); } catch { /* the trip still plays without it */ } }

async function pasted() {
  const { short, places } = parsePaste($("t-paste").value), msg = $("t-paste-msg"), go = $("t-paste-go"); msg.dataset.state = "error";
  if (short) { text(msg, "That is a short link. Open it, then copy the long address from the browser and paste that."); return; }
  if (places.length < 2) { text(msg, "Write at least two places, one on each line."); return; }
  go.disabled = true; msg.dataset.state = "busy"; const got = [], lost = [];
  try { for (const p of places) { text(msg, `Finding ${p.name}…`); const s = p.lat !== undefined ? p : await best(p.name, got.length ? [got[got.length - 1].lng, got[got.length - 1].lat] : null); if (s) got.push(s); else lost.push(p.name); } } catch { go.disabled = false; msg.dataset.state = "error"; text(msg, "The place list did not load. Check your connection and try again."); return; }
  go.disabled = false;
  if (got.length < 2) { msg.dataset.state = "error"; text(msg, `Not found: ${lost.join(", ")}. Check the spelling.`); return; }
  edit((t) => got.reduce((x, s) => addStop(x, s), { ...t, stops: [] })); $("d-paste").close(); $("t-paste").value = ""; text(msg, "");
  undo(lost.length ? `Added ${got.length} places. Not found: ${lost.slice(0, 3).join(", ")}${lost.length > 3 ? "…" : ""}.` : `Added ${got.length} places.`);
}
export function bindRoute() {
  finder($("t-find"), $("t-list"), $("t-find-msg"), (s) => { edit((t) => addStop(t, s)); $("t-find").focus({ preventScroll: true }); });
  on($("t-home"), "click", () => edit(backHome)); on($("t-trip"), "click", () => { edit(tripFromHome); toast(`New trip from ${trip().stops[0].name}. Add where it goes.`); $("t-find").focus(); });
  for (const b of ["t-paste-open", "t-paste-open2"]) on($(b), "click", () => { $("d-paste").showModal(); $("t-paste").focus(); }); on($("t-paste-go"), "click", pasted);
}
