// welcome screen of the vault.
import { BRAND } from "../../../lib/brand";
import * as db from "../../../lib/db";
import { reload, updateSettings } from "../state";
import { h, put, safely, toast, } from "../ui";
import { demoChats } from "../../../lib/demo";

// ---------- welcome + consent (Chrome Web Store: disclosure and a yes inside the extension, before any reading)
export function viewWelcome() {
  const box = h("input", { type: "checkbox", id: "agree" }) as HTMLInputElement;
  const go = h("button", { class: "btn primary", type: "button", disabled: true }, "Start my vault");
  box.addEventListener("change", () => { go.toggleAttribute("disabled", !box.checked); });
  go.addEventListener("click", async () => { await updateSettings({ consent: true }); location.hash = "#search"; toast("Your vault is ready. Open any chat on an AI site and press Save."); });
  const demo = h("button", { class: "btn", type: "button" }, "Try it with 6 sample chats first");
  demo.addEventListener("click", async () => {
    await updateSettings({ consent: true });
    await safely("add the sample chats", async () => { for (const c of demoChats()) await db.saveChat(c, "demo"); await reload(); });
    location.hash = "#search";
  });
  put(
    h("section", { class: "hero" },
      h("h1", {}, "Every AI chat you've had, in one place you control"),
      h("p", {}, "Save chats from ChatGPT, Claude, Gemini, DeepSeek, Grok, Perplexity and Copilot. Search all of them at once, star the answers you need, and export them. Your chats stay on this computer."),
    ),
    h("div", { class: "vine", "aria-hidden": "true" }),
    h("section", { class: "card stack" },
      h("h2", {}, "What this extension reads, in plain words"),
      h("ul", { class: "ticks" },
        h("li", {}, "It reads a chat only on those 7 AI sites, and only when you press Save, use the shortcut, or turn on auto-save for a site."),
        h("li", {}, "What it saves stays in this browser. No Kalpa Labs server, no analytics, no ads, and nothing is sold."),
        h("li", {}, "It never sends messages for you and never changes your chats on the AI site."),
        h("li", {}, "You can export or delete everything any time, from Settings."),
      ),
      h("label", { class: "check", for: "agree" }, box, h("span", {}, `I understand, and I'm happy for ${BRAND.name} to save the chats I choose on this computer.`)),
      h("div", { class: "row" }, go, demo),
      h("p", { class: "small" }, "No ads, no pop-ups on the AI sites, no selling data, ever. ", h("a", { href: "#trust" }, "See the privacy proof")),
    ),
  );
}

