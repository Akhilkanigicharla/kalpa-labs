// Projects: start a new story, open a saved one, and the save chip in the toolbar.

import { clean } from "../story/schema.js";
import { $, text, toast } from "../ui/dom.js";
import { LAST, app, ls, pid, story } from "./ctx.js";

export function newProject(st, save = true) {
  if (app.autosave) app.autosave.flush();
  app.id = pid(); app.sel = 0; app.t = 0;
  app.hist.reset(clean(st));
  ls.set(LAST, app.id);
  if (save) app.autosave.schedule({ id: app.id, story: story() });
  else saveState("idle");
}
export async function openProject(id) {
  const rec = await app.store.get(id).catch(() => null);
  if (!rec || !rec.story) return false;
  if (app.autosave) await app.autosave.flush();
  app.id = rec.id; app.sel = 0; app.t = 0;
  app.hist.reset(clean(rec.story));
  ls.set(LAST, app.id);
  saveState("saved");
  return true;
}
export function saveState(state, msg) {
  const chip = $("ms-save");
  chip.dataset.state = state;
  text(chip, { saving: "Saving…", saved: "Saved on this device", error: "Not saved", idle: "Not saved yet" }[state] || "");
  chip.title = msg || "";
  if (state === "error" && msg && !saveState.warned) { saveState.warned = true; toast(msg, { ms: 9000 }); }
}
