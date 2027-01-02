// The buyer's saved trips: open, copy or delete each one. They live in this browser only.
import { $, ago, clear, clone, on, text, toast } from "../../ui/dom.js";
import { blank } from "../model.js";
import { app, trip } from "./ctx.js";

function say(box, words) {
  const p = document.createElement("li");
  p.className = "empty";
  p.textContent = words;
  clear(box).appendChild(p);
}
function waiting(box) {
  clear(box);
  for (let i = 0; i < 2; i++) {
    const s = document.createElement("li");
    s.className = "skel-row";
    box.appendChild(s);
  }
}
const close = () => $("d-list").open && $("d-list").close();

// open(record) and start(story) come from the page's main file.
export function bindList({ open, start }) {
  async function copy(r) {
    const rec = await app.store.get(r.id);
    if (rec) await start({ ...rec.story, title: rec.story.title ? `${rec.story.title} copy`.slice(0, 60) : "" });
    app.autosave.schedule({ id: app.id, story: trip() });
    close();
    toast("Copy opened.");
  }
  async function remove(r, li) {
    const rec = await app.store.get(r.id);
    await app.store.del(r.id);
    li.remove();
    if (r.id === app.id) await start(blank());
    const onAction = async () => {
      await app.store.put(rec);
      await open(rec);
      close();
    };
    toast(`${r.title} deleted.`, { action: "Undo", onAction });
  }
  function row(r) {
    const li = clone("tpl-trip"),
      q = (c) => li.querySelector(c);
    if (r.id === app.id) li.setAttribute("aria-current", "true");
    text(q("b"), r.title);
    text(q("small"), `${r.stops} stop${r.stops === 1 ? "" : "s"} · ${ago(r.updated)}`);
    on(q(".a-open"), "click", async () => {
      const rec = await app.store.get(r.id);
      if (rec) await open(rec);
      close();
    });
    on(q(".a-copy"), "click", () => copy(r));
    on(q(".a-del"), "click", () => remove(r, li));
    return li;
  }
  on($("ms-list-open"), "click", async () => {
    const box = $("t-list-items");
    waiting(box);
    $("d-list").showModal();
    await app.autosave.flush();
    let rows;
    try {
      rows = await app.store.list();
    } catch {
      return say(box, "This browser blocked storage (private window?), so trips can't be listed.");
    }
    if (!rows.length) return say(box, "No trips yet. The first place you add saves itself here.");
    clear(box).append(...rows.map(row));
  });
  on($("t-new"), "click", async () => {
    await start(blank());
    close();
    $("t-find").focus();
  });
}
