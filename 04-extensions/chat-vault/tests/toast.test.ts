// @vitest-environment happy-dom
import { beforeAll, describe, expect, it, vi } from "vitest";

let ui: typeof import("../entrypoints/vault/ui");
beforeAll(async () => {
  document.body.innerHTML = '<main id="main"></main><input id="q"><div id="toasts" role="status" aria-live="polite"></div>';
  ui = await import("../entrypoints/vault/ui");
});
const host = () => document.getElementById("toasts")!;

describe("toasts", () => {
  it("are announced politely and can be dismissed", () => {
    ui.toast("Saved.");
    expect(host().getAttribute("aria-live")).toBe("polite");
    const t = host().querySelector(".toast")!;
    (t.querySelector(".toast-x") as HTMLButtonElement).click();
    expect(host().children).toHaveLength(0);
  });
  it("never pile up past three", () => {
    for (let i = 0; i < 5; i++) ui.toast(`n${i}`);
    expect(host().children).toHaveLength(3);
    expect(host().textContent).toContain("n4");
    host().replaceChildren();
  });
  it("go away on a move to another place, except the one the move itself just made (its Undo)", () => {
    vi.useFakeTimers();
    vi.setSystemTime(1_000_000);
    ui.toast("Old note");
    vi.setSystemTime(1_002_000);
    const undo = vi.fn();
    ui.toast("Deleted.", { undo });
    ui.clearToasts();
    expect(host().textContent).not.toContain("Old note");
    expect(host().textContent).toContain("Deleted.");
    (host().querySelector(".toast-act") as HTMLButtonElement).click();
    expect(undo).toHaveBeenCalled();
    vi.useRealTimers();
  });
});
