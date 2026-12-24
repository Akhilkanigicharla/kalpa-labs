import test from "node:test";
import assert from "node:assert/strict";
import { createHistory, moveScene, removeScene, insertScene, setScene, LIMIT } from "../src/state/history.js";
import { createAutosave, memoryStore } from "../src/state/autosave.js";
import { clean } from "../src/story/schema.js";

const story = () => clean({ scenes: [{ duration: 1, subtitle: "a" }, { duration: 2, subtitle: "b" }, { duration: 3, subtitle: "c" }] });

test("undo / redo, and a new edit clears redo", () => {
  let clock = 0;
  const h = createHistory(story(), { now: () => (clock += 1000) });
  h.apply((s) => setScene(s, 0, { subtitle: "x" }));
  h.apply((s) => setScene(s, 1, { subtitle: "y" }));
  assert.equal(h.undo().scenes[1].subtitle, "b");
  assert.equal(h.redo().scenes[1].subtitle, "y");
  h.undo(); h.apply((s) => setScene(s, 2, { subtitle: "z" }));
  assert.equal(h.canRedo(), false);
  h.undo(); h.undo();
  assert.equal(h.get().scenes[0].subtitle, "a");
  assert.equal(h.canUndo(), false);
});

test("typing in one field merges into one undo step; other fields don't", () => {
  let clock = 0;
  const h = createHistory(story(), { now: () => (clock += 100) });
  for (const t of ["H", "He", "Hel", "Hello"]) h.apply((s) => setScene(s, 0, { subtitle: t }), "0.subtitle");
  h.apply((s) => setScene(s, 0, { duration: 5 }), "0.duration");
  h.undo();
  assert.equal(h.get().scenes[0].subtitle, "Hello");
  h.undo();
  assert.equal(h.get().scenes[0].subtitle, "a");
});

test("history is capped and a no-op change adds nothing", () => {
  const h = createHistory(story());
  for (let i = 0; i < LIMIT + 30; i++) h.apply((s) => setScene(s, 0, { duration: 1 + (i % 7) / 10 + 0.01 }));
  let n = 0; while (h.canUndo()) { h.undo(); n++; }
  assert.equal(n, LIMIT);
  const before = h.get(); h.apply((s) => s); assert.equal(h.get(), before);
});

test("scene helpers never mutate and refuse bad indexes", () => {
  const s = story(), frozen = JSON.stringify(s);
  assert.deepEqual(moveScene(s, 0, 2).scenes.map((x) => x.subtitle), ["b", "c", "a"]);
  assert.equal(moveScene(s, 0, 9), s);
  assert.equal(removeScene(s, 1).scenes.length, 2);
  assert.equal(removeScene(clean({ scenes: [{}] }), 0).scenes.length, 1, "the last scene can't be removed");
  assert.equal(insertScene(s, 1, { id: "snew", duration: 2 }).scenes[1].id, "snew");
  assert.equal(JSON.stringify(s), frozen);
});

const fakeTimers = () => { const q = []; return { q, setTimeout: (f) => (q.push(f), q.length), clearTimeout: (id) => { q[id - 1] = null; }, run: () => q.splice(0).forEach((f) => f && f()) }; };

test("autosave debounces many edits into one write and reports Saved", async () => {
  const store = memoryStore(), states = [], timers = fakeTimers();
  let writes = 0; const put = store.put; store.put = async (r) => { writes++; return put(r); };
  const a = createAutosave(store, { timers, onState: (s) => states.push(s) });
  for (let i = 0; i < 5; i++) a.schedule({ id: "p1", story: clean({ title: "T" + i }) });
  timers.run(); await a.flush();
  assert.equal(writes, 1);
  assert.equal((await store.get("p1")).story.title, "T4");
  assert.equal(states.at(-1), "saved");
  assert.equal((await store.list())[0].title, "T4");
});

test("autosave says plainly when storage is full, and flush() writes at once", async () => {
  const states = [], timers = fakeTimers();
  const full = { put: async () => { const e = new Error("quota"); e.name = "QuotaExceededError"; throw e; } };
  const a = createAutosave(full, { timers, onState: (s, m) => states.push([s, m]) });
  a.schedule({ id: "p", story: clean({}) });
  await a.flush();
  assert.equal(states.at(-1)[0], "error");
  assert.match(states.at(-1)[1], /storage is full/);
});
