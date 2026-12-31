// Story settings, story files and the start and my-stories dialogs.

import { fileName } from "../export/plan.js";
import { EXAMPLES } from "../story/examples.js";
import { parseText, storyToText } from "../story/parse-text.js";
import { LIMITS, clean, toSkill } from "../story/schema.js";
import { TEMPLATES, fromTemplate } from "../story/templates.js";
import { $, ago, clear, clone, on, show, text, toast } from "../ui/dom.js";
import { app, edit, pid, story } from "./ctx.js";
import { draw, select, sizeCanvas, tab, undo } from "./preview.js";
import { openPro } from "./pro.js";
import { placesSettled } from "./places.js";
import { newProject, openProject } from "./projects.js";

export function fillStory() {
  const st = story();
  $("g-title").value = st.title;
  for (const r of document.querySelectorAll("input[name=aspect]")) r.checked = r.value === st.aspect;
  for (const r of document.querySelectorAll("input[name=style]")) r.checked = r.value === st.style;
  $("g-lang").value = st.lang; $("g-numfmt").value = st.numfmt; $("g-credit").value = st.credit || "";
}
// Did the buyer name this story? If not, its title came from a sample or its first line, and goes with the old words.
function isOwnTitle(st) {
  return st.named || !(TEMPLATES.some((t) => t.name === st.title) || st.title === parseText(storyToText(st)).title);
}
// A ready story names its own sources; they go with its words.
const isSampleCredit = (credit) => !!credit && Object.values(EXAMPLES).some((x) => x.credit === credit);
export function bindStory() {
  on($("g-title"), "input", (e) => edit((st) => ({ ...st, title: e.target.value, named: !!e.target.value.trim() }), "title"));
  on($("g-credit"), "input", (e) => edit((st) => ({ ...st, credit: e.target.value }), "credit"));
  for (const r of document.querySelectorAll("input[name=aspect]")) on(r, "change", () => { edit((st) => ({ ...st, aspect: r.value })); requestAnimationFrame(() => { sizeCanvas(); draw(); }); });
  for (const r of document.querySelectorAll("input[name=style]")) on(r, "change", () => { edit((st) => ({ ...st, style: r.value })); if (r.value === "night" && !app.pro.pro) toast("The night look is part of Pro. Preview it freely; free exports use the old atlas look.", { action: "See Pro", onAction: openPro, ms: 8000 }); });
  on($("g-lang"), "change", (e) => edit((st) => ({ ...st, lang: e.target.value })));
  on($("g-numfmt"), "change", (e) => edit((st) => ({ ...st, numfmt: e.target.value })));
  on($("g-save-file"), "click", () => download(new Blob([JSON.stringify({ kalpa: "map-story", v: 1, story: story() }, null, 2)], { type: "application/json" }), fileName(story().title, { quality: "story", ext: "json" }).replace("-story.json", ".mapstory.json")));
  on($("g-open-file"), "change", openFile);
  on($("g-skill"), "click", async () => {
    const json = JSON.stringify(toSkill(story()), null, 2);
    try { await navigator.clipboard.writeText(json); toast("Copied. Paste it into Claude with the Map Story skill."); }
    catch { download(new Blob([json], { type: "application/json" }), "story-for-claude.json"); toast("Saved as a file you can upload to Claude."); }
  });
  on($("g-text"), "click", () => { $("d-text-box").value = storyToText(story()); text($("d-text-err"), ""); $("d-text").showModal(); });
  on($("d-text-go"), "click", () => {
    const st = parseText($("d-text-box").value, { title: isOwnTitle(story()) ? story().title : "", lang: story().lang, aspect: story().aspect, isRegion: (n) => !!app.world.region(n) });
    if (!$("d-text-box").value.trim()) return text($("d-text-err"), "Type at least one line.");
    edit((cur) => ({ ...cur, title: st.title, credit: isSampleCredit(cur.credit) ? "" : cur.credit, scenes: st.scenes }));
    fillStory();
    $("d-text").close();
    tab("scenes"); select(0);
    toast(`${st.scenes.length} scenes made.`, { action: "Undo", onAction: undo });
  });
}
export async function openFile(e) {
  const f = e.target.files && e.target.files[0];
  e.target.value = "";
  if (!f) return;
  if (f.size > LIMITS.importBytes) return toast("That file is too big for a story (over 256 KB).");
  try {
    const j = JSON.parse(await f.text());
    const st = clean(j && j.story ? j.story : j);
    newProject(st);
    tab("scenes");
    toast(`Opened "${st.title}".`);
  } catch { toast("That file isn't a Map Story file."); }
}
export function download(blob, name) {
  const a = document.createElement("a"), url = URL.createObjectURL(blob);
  a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}

// ---------- dialogs: start, my stories ----------
export function openStart() {
  const box = clear($("d-start-tpl"));
  for (const tp of TEMPLATES) {
    const b = document.createElement("button");
    b.type = "button"; b.setAttribute("role", "listitem");
    const n = document.createElement("b"); n.textContent = tp.name;
    const m = document.createElement("small"); m.textContent = tp.blurb;
    b.append(n, m);
    if (tp.id === "telangana-te") n.lang = "te";
    on(b, "click", () => { newProject(fromTemplate(tp.id)); $("d-start").close(); tab("scenes"); toast(`"${story().title}" is ready to change.`); });
    box.appendChild(b);
  }
  text($("d-type-err"), "");
  if (!$("d-start").open) $("d-start").showModal();
}
export async function openList() {
  const ul = $("d-list-items");
  ul.setAttribute("aria-busy", "true");
  if (!$("d-list").open) $("d-list").showModal();
  await app.autosave.flush();
  let list = [];
  try { list = await app.store.list(); } catch { list = []; }
  clear(ul);
  ul.setAttribute("aria-busy", "false");
  show($("d-list-empty"), !list.length);
  for (const it of list) {
    const li = clone("t-story");
    text(li.querySelector(".st-title"), it.title);
    text(li.querySelector(".st-meta"), `${it.scenes} scene${it.scenes === 1 ? "" : "s"} · ${it.aspect} · ${ago(it.updated)}`);
    if (it.id === app.id) li.setAttribute("aria-current", "true");
    const op = li.querySelector(".st-open"), dp = li.querySelector(".st-dup"), dl = li.querySelector(".st-del");
    op.setAttribute("aria-label", `Open ${it.title}`); dp.setAttribute("aria-label", `Copy ${it.title}`); dl.setAttribute("aria-label", `Delete ${it.title}`);
    on(op, "click", async () => { if (await openProject(it.id)) { $("d-list").close(); tab("scenes"); } else toast("That story could not be opened."); });
    on(dp, "click", async () => {
      const rec = await app.store.get(it.id);
      if (!rec) return;
      await app.store.put({ ...rec, id: pid(), story: { ...rec.story, title: (rec.story.title + " (copy)").slice(0, LIMITS.title) }, updated: Date.now() });
      openList();
    });
    on(dl, "click", async () => {
      const rec = await app.store.get(it.id);
      await app.store.del(it.id);
      const wasOpen = it.id === app.id;
      toast(`Deleted "${it.title}".`, { action: "Undo", onAction: async () => { if (rec) { await app.store.put(rec); if (wasOpen) await openProject(rec.id); if ($("d-list").open) openList(); } } });
      if (wasOpen) {
        const rest = (await app.store.list()).filter((x) => x.id !== it.id);
        if (rest.length) await openProject(rest[0].id); else newProject(fromTemplate("blank"), false);
      }
      openList();
    });
    ul.appendChild(li);
  }
}
export function bindDialogs() {
  on($("d-type-go"), "click", () => {
    const v = $("d-type").value;
    if (!v.trim()) { text($("d-type-err"), "Type at least one line, like: India: In 1930 the British taxed salt."); $("d-type").focus(); return; }
    newProject(parseText(v, { isRegion: (n) => !!app.world.region(n) }));
    $("d-start").close(); $("d-type").value = ""; tab("scenes");
    placesSettled().then(() => {
    const bad = app.compiled.issues.length;
    toast(bad ? `${story().scenes.length} scenes made. ${bad} place name${bad === 1 ? "" : "s"} to check.` : `${story().scenes.length} scenes made.`);
    });
  });
  on($("ms-first-new"), "click", () => { show($("ms-first"), false); openStart(); });
  on($("ms-first-x"), "click", () => { show($("ms-first"), false); $("f-view").focus(); });
  on($("d-list-new"), "click", () => { $("d-list").close(); openStart(); });
}
