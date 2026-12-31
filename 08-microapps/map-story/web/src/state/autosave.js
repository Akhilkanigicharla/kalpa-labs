// Autosave: every change is written to the browser's own storage after a short pause (debounce), so nothing is lost when the
// tab closes (TravelBoast's top complaint). The store is passed in (IndexedDB in the app, a Map in tests).
// States reported to the UI: "saving", "saved", "error" (with a plain message).

export const DELAY = 400;

export function createAutosave(store, { delay = DELAY, onState = () => {}, timers = globalThis } = {}) {
  let pending = null, timer = null, running = Promise.resolve();
  const write = async () => {
    timer = null;
    const rec = pending;
    pending = null;
    if (!rec) return;
    onState("saving");
    try {
      await store.put({ ...rec, updated: Date.now() });
      onState(pending ? "saving" : "saved");
    } catch (e) {
      const full = e && (e.name === "QuotaExceededError" || /quota/i.test(String(e.message)));
      onState("error", full ? "Not saved: this browser's storage is full. Export your story as a file to keep it." : "Not saved: this browser blocked storage (private window?). Export your story as a file to keep it.");
    }
  };
  return {
    schedule(rec) {
      pending = rec;
      onState("saving");
      if (timer) timers.clearTimeout(timer);
      timer = timers.setTimeout(() => { running = running.then(write); }, delay);
    },
    // Write now (before leaving the page, opening another story or exporting).
    flush() {
      if (timer) { timers.clearTimeout(timer); timer = null; running = running.then(write); }
      return running;
    },
  };
}

// A project list entry, small enough to show in "My stories" without loading every story.
export const summary = (rec) => ({ id: rec.id, title: rec.story.title, updated: rec.updated || 0, scenes: rec.story.scenes.length, aspect: rec.story.aspect });

export function memoryStore(line = summary, only = () => true) {
  const m = new Map();
  return {
    kind: "memory",
    async get(id) { const v = m.get(id); return v ? JSON.parse(v) : null; },
    async put(rec) { m.set(rec.id, JSON.stringify(rec)); },
    async del(id) { m.delete(id); },
    async list() { return [...m.values()].map((v) => JSON.parse(v)).filter(only).map(line).sort((a, b) => b.updated - a.updated); },
  };
}
