// search screen of the vault.
import * as db from "../../../lib/db";
import { firstLine, } from "../../../lib/model";
import { chats, index, reload, render, } from "../state";
import { day, h, icon, markTerms, plural, put, qInput, safely, siteBadge, } from "../ui";
import { demoChats } from "../../../lib/demo";
import { dropChip, parseQuery, snippet } from "../../../lib/search";

// ---------- search (home)
export function viewSearch() {
  const q = qInput.value;
  const p = parseQuery(q);
  if (!chats.length) {
    put(emptyVault());
    return;
  }
  const chips = h("div", { class: "chips", "aria-label": "Filters found in your search" }, ...p.chips.map((c) =>
    h("button", { class: "chip", type: "button", "aria-label": `Remove filter ${c.label}`, onclick: () => { qInput.value = dropChip(qInput.value, c); render(); } }, c.label, h("span", { class: "x", "aria-hidden": "true" }, "×"))));
  const hits = index.search(p.text, p.filters, 60);
  const head = q.trim()
    ? h("p", { class: "muted small" }, hits.length ? `${plural(hits.length, "match")}${hits.length === 60 ? "+" : ""}` : "No matches. Try fewer words, or remove a filter.")
    : h("div", {}, h("h1", {}, "Your vault"), h("p", { class: "muted" }, `${plural(chats.length, "chat")} from ${new Set(chats.map((c) => c.site)).size} AI sites. Search by words, a site ("from claude") or a time ("last week").`));
  const list = h("ul", { class: "results" }, ...hits.map((hit) => h("li", {}, h("a", { class: "hit", href: `#chat/${encodeURIComponent(hit.chat.id)}${hit.i ? `/${hit.i}` : ""}` },
    h("div", { class: "card" },
      h("div", { class: "meta" }, siteBadge(hit.chat.site), h("span", {}, day(hit.chat.updatedAt)), hit.chat.pinned ? h("span", {}, "Pinned") : null),
      h("h3", {}, hit.chat.title),
      hit.prompt ? h("p", { class: "q" }, `You: ${firstLine(hit.prompt, 140)}`) : null,
      markTerms(h("p", { class: "a" }, snippet(hit.answer || hit.prompt, hit.terms)), hit.terms),
    )))));
  put(chips, head, list);
}
export function emptyVault() {
  return h("section", { class: "card empty stack" },
    icon('<path d="M5 4h11l3 3v13H5z"/><path d="M8 4v5h7V4M8 20v-6h8v6"/>'),
    h("h2", {}, "Your vault is empty"),
    h("p", { class: "muted" }, "Open a chat on ChatGPT, Claude, Gemini, DeepSeek, Grok, Perplexity or Copilot and press the Save button at the bottom right, or press Alt+Shift+S."),
    h("div", { class: "row", style: "justify-content:center" },
      h("a", { class: "btn primary", href: "#import" }, "Import my chat history"),
      h("button", { class: "btn", type: "button", onclick: async () => { await safely("add the sample chats", async () => { for (const c of demoChats()) await db.saveChat(c, "demo"); await reload(); }); render(); } }, "Add 6 sample chats")),
  );
}

