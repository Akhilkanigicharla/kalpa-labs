// Undo / redo for the story being edited. Stories are plain JSON, replaced (never mutated) on each change, so a history entry
// is just the previous object. Typing in one field merges into one step (`key` + within MERGE_MS), so undo goes back a word
// group, not a letter. Capped at LIMIT steps.

export const LIMIT = 100;
const MERGE_MS = 800;

export function createHistory(initial, { now = () => Date.now(), onChange = () => {} } = {}) {
  let past = [], future = [], present = initial, lastKey = null, lastAt = 0;
  const emit = (why) => onChange(present, why);
  return {
    get: () => present,
    canUndo: () => past.length > 0,
    canRedo: () => future.length > 0,
    // Apply a change. `fn` gets the current story and returns the next one. `key` names the field for merging.
    apply(fn, key = null) {
      const next = fn(present);
      if (next === present || next == null) return present;
      const t = now();
      const merge = key && key === lastKey && t - lastAt < MERGE_MS && past.length > 0;
      if (!merge) { past.push(present); if (past.length > LIMIT) past.shift(); }
      present = next; future = []; lastKey = key; lastAt = t;
      emit("edit");
      return present;
    },
    // A change the buyer didn't make (a place found for a name they typed): not a step of its own to undo.
    amend(fn) {
      const next = fn(present);
      if (next === present || next == null) return present;
      present = next;
      emit("amend");
      return present;
    },
    undo() {
      if (!past.length) return present;
      future.push(present); present = past.pop(); lastKey = null;
      emit("undo");
      return present;
    },
    redo() {
      if (!future.length) return present;
      past.push(present); present = future.pop(); lastKey = null;
      emit("redo");
      return present;
    },
    // Load another story (open a project): history starts again.
    reset(story) { past = []; future = []; present = story; lastKey = null; emit("load"); return present; },
  };
}

// Small immutable helpers used by the editor.
export const setScene = (story, i, patch) => ({ ...story, scenes: story.scenes.map((s, j) => (j === i ? { ...s, ...patch } : s)) });

export function moveScene(story, from, to) {
  const n = story.scenes.length;
  if (from === to || from < 0 || to < 0 || from >= n || to >= n) return story;
  const scenes = [...story.scenes];
  const [s] = scenes.splice(from, 1);
  scenes.splice(to, 0, s);
  return { ...story, scenes };
}

export function removeScene(story, i) {
  if (story.scenes.length <= 1 || i < 0 || i >= story.scenes.length) return story;
  return { ...story, scenes: story.scenes.filter((_, j) => j !== i) };
}

export function insertScene(story, i, scene) {
  const scenes = [...story.scenes];
  scenes.splice(Math.max(0, Math.min(i, scenes.length)), 0, scene);
  return { ...story, scenes };
}
