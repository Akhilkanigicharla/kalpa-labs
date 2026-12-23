// Welcome: one step. What it does in one sentence, one yes (Chrome Web Store: disclosure and consent inside the extension,
// before any reading), one button, then straight to the import wizard.
import { BRAND } from "../../../lib/brand";
import * as db from "../../../lib/db";
import { demoChats } from "../../../lib/demo";
import { reload, updateSettings } from "../state";
import { h, put, safely } from "../ui";

export function viewWelcome() {
  const box = h("input", { type: "checkbox", id: "agree" }) as HTMLInputElement;
  const go = h("button", { class: "btn primary big", type: "button", disabled: true }, "Start my vault");
  const why = h("p", { class: "small muted", id: "agreeWhy", "aria-live": "polite" }, "Tick the box above to start.");
  box.addEventListener("change", () => { go.toggleAttribute("disabled", !box.checked); why.hidden = box.checked; });
  go.addEventListener("click", async () => { go.disabled = true; await updateSettings({ consent: true }); location.hash = "#import"; });
  const demo = h("button", { class: "linkish small", type: "button" }, "Or look around with 6 sample chats first");
  demo.addEventListener("click", async () => {
    demo.disabled = true;
    await updateSettings({ consent: true });
    await safely("add the sample chats", async () => { for (const c of demoChats()) await db.saveChat(c, "demo"); await reload(); });
    location.hash = "#search";
  });
  put(h("section", { class: "welcome card", "aria-labelledby": "welcomeTitle" },
    h("h1", { id: "welcomeTitle" }, "Find any answer from any AI chat you've had."),
    h("p", { class: "lead" }, `${BRAND.name} keeps your chats from ChatGPT, Claude, Gemini, DeepSeek, Grok, Perplexity and Copilot in one place you can search, on this computer.`),
    h("label", { class: "check consent", for: "agree" }, box,
      h("span", {}, "Save the chats I choose in this browser. They're never sent to us or anyone else. ", h("a", { href: "#trust" }, "What it can see"))),
    go, why, demo));
}
