import { describe, expect, it } from "vitest";
import { CHANGED_KEY, changeNote, MAX_IDS, readChange } from "../lib/changes";

describe("save notes between the background and the vault", () => {
  it("round-trips the ids of the chats that changed", () => {
    const note = changeNote(["chatgpt:1", "chatgpt:1", "claude:2"], 5);
    const got = readChange({ [CHANGED_KEY]: { newValue: note[CHANGED_KEY] } }, "local");
    expect(got).toEqual({ ids: ["chatgpt:1", "claude:2"], all: false, at: 5 });
  });
  it("asks for a full reload when too many chats changed at once", () => {
    const ids = Array.from({ length: MAX_IDS + 1 }, (_, i) => `x:${i}`);
    expect(changeNote(ids)[CHANGED_KEY]).toMatchObject({ ids: [], all: true });
  });
  it("ignores other keys, other storage areas and malformed notes", () => {
    expect(readChange({ consent: { newValue: true } }, "local")).toBeNull();
    expect(readChange({ [CHANGED_KEY]: { newValue: { ids: ["a"] } } }, "sync")).toBeNull();
    expect(readChange({ [CHANGED_KEY]: { newValue: "nope" } }, "local")).toBeNull();
    expect(readChange({ [CHANGED_KEY]: { newValue: { ids: ["ok", 3, ""] } } }, "local")?.ids).toEqual(["ok"]);
  });
});
