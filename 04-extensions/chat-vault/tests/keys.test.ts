// Keyboard rules of the results lists (lib/listnav.ts) and marking every searched word (lib/highlight.ts).
import { describe, expect, it } from "vitest";
import { highlightTerms, markParts } from "../lib/highlight";
import { barText } from "../lib/meaning-bar";
import { enterAction, escapeAction, keepPick, nextIndex, siteForKey, sitesIn, toggleSite } from "../lib/listnav";

describe("picking a result with the arrows", () => {
  it("Down from nothing picks the first, Up from nothing the last, both wrap", () => {
    expect(nextIndex("ArrowDown", -1, 5)).toBe(0);
    expect(nextIndex("ArrowDown", 3, 5)).toBe(4);
    expect(nextIndex("ArrowDown", 4, 5)).toBe(0);
    expect(nextIndex("ArrowUp", -1, 5)).toBe(4);
    expect(nextIndex("ArrowUp", 0, 5)).toBe(4);
    expect(nextIndex("ArrowUp", 2, 5)).toBe(1);
  });
  it("Home and End jump; an empty list picks nothing; other keys keep the pick inside the list", () => {
    expect(nextIndex("Home", 3, 5)).toBe(0);
    expect(nextIndex("End", 0, 5)).toBe(4);
    expect(nextIndex("ArrowDown", -1, 0)).toBe(-1);
    expect(nextIndex("x", 7, 3)).toBe(2);
  });
  it("a redraw keeps the same chat picked, or picks nothing when it is gone", () => {
    expect(keepPick("b", ["a", "b", "c"])).toBe(1);
    expect(keepPick("z", ["a", "b"])).toBe(-1);
    expect(keepPick(null, ["a"])).toBe(-1);
  });
});

describe("Enter, Ctrl/Cmd+Enter and Escape", () => {
  it("Enter opens the saved chat; Ctrl or Cmd + Enter the original, only when there is a link", () => {
    expect(enterAction({}, 0, true)).toBe("open-saved");
    expect(enterAction({ ctrlKey: true }, 0, true)).toBe("open-original");
    expect(enterAction({ metaKey: true }, 2, true)).toBe("open-original");
    expect(enterAction({ ctrlKey: true }, 0, false)).toBe("none");
    expect(enterAction({}, -1, true)).toBe("none");
    expect(enterAction({ shiftKey: true }, 0, true)).toBe("none");
  });
  it("Escape clears words first, then leaves the box", () => {
    expect(escapeAction("python")).toBe("clear");
    expect(escapeAction("  ")).toBe("blur");
  });
});

describe("Alt+1..7 site filters", () => {
  it("reads the physical key, so Option+1 on a Mac (which types ¡) still works", () => {
    expect(siteForKey({ altKey: true, code: "Digit1" })).toBe("chatgpt");
    expect(siteForKey({ altKey: true, code: "Digit7" })).toBe("copilot");
    expect(siteForKey({ altKey: true, code: "Numpad2" })).toBe("claude");
    expect(siteForKey({ altKey: true, code: "Digit8" })).toBeNull();
    expect(siteForKey({ altKey: true, ctrlKey: true, code: "Digit1" })).toBeNull();
    expect(siteForKey({ code: "Digit1" })).toBeNull();
  });
  it("writes the filter into the words and takes it out again", () => {
    const on = toggleSite("python error", "claude");
    expect(on).toBe("python error from claude");
    expect(sitesIn(on)).toEqual(["claude"]);
    const two = toggleSite(on, "chatgpt");
    expect(sitesIn(two)).toEqual(["claude", "chatgpt"]);
    expect(toggleSite(two, "claude")).toBe("python error from chatgpt");
    expect(toggleSite("python from gpt", "chatgpt")).toBe("python");   // a filter typed another way is found too
    expect(toggleSite("", "grok")).toBe("from grok");
  });
});

describe("every searched word is marked, not only the first", () => {
  it("joins the words the index matched with the words as typed, without filler", () => {
    const t = highlightTerms(["sourdough", "fridge"], "sourd fridge to");
    expect(t).toEqual(expect.arrayContaining(["sourdough", "fridge", "sourd"]));
    expect(t).not.toContain("to");
    expect(highlightTerms([], "to the")).toEqual(["to", "the"]);   // only filler: keep it
  });
  it("marks all of them in one pass, longest first", () => {
    const parts = markParts("Sourdough proof in the fridge, then sourdough again", ["sourd", "sourdough", "fridge"]);
    expect(parts.filter((p) => p.mark).map((p) => p.text)).toEqual(["Sourdough", "fridge", "sourdough"]);
    expect(parts.map((p) => p.text).join("")).toBe("Sourdough proof in the fridge, then sourdough again");
  });
  it("leaves text alone with nothing to mark, and treats words as text, never patterns", () => {
    expect(markParts("a (b) c", [])).toEqual([{ text: "a (b) c", mark: false }]);
    expect(markParts("x c++ y", ["c++"]).find((p) => p.mark)?.text).toBe("c++");
  });
});

describe("the meaning-search bar under the header", () => {
  it("counts learning progress and hides when ready or off", () => {
    expect(barText({ phase: "learning", done: 1240, total: 5000 })).toEqual({ text: "Learning your chats for meaning search: 1,240 of 5,000", pct: 24 });
    expect(barText({ phase: "downloading", done: 50, total: 100 })?.text).toBe("Downloading the meaning-search model: 50%");
    expect(barText({ phase: "ready", done: 5000, total: 5000 })).toBeNull();
    expect(barText({ phase: "off", done: 0, total: 0 })).toBeNull();
    expect(barText({ phase: "learning", done: 0, total: 0 })).toBeNull();
  });
});
