// search screen of the vault.
import * as db from "../../../lib/db";
import { firstLine, } from "../../../lib/model";
import { chats, index, reload, render, } from "../state";
import { day, h, icon, markTerms, plural, put, qInput, safely, siteBadge, } from "../ui";
import { demoChats } from "../../../lib/demo";
import { around, type ChatGroup, dropChip, groupHits, parseQuery, snippet } from "../../../lib/search";
import { kvGet, kvSet } from "../../../lib/db";
import { getSeen } from "../../../lib/seen";
import { isOn, meaningHits } from "../meaning";

// ---------- search (home): one card per chat, the exact matching messages inside it (ReFind, arXiv 2608.12888)
export async function viewSearch() {
  const q = qInput.value;
  const p = parseQuery(q);
  if (!chats.length) {
    put(emptyVault());
    return;
  }
  const chips = h("div", { class: "chips", "aria-label": "Filters found in your search" }, ...p.chips.map((c) =>
    h("button", { class: "chip", type: "button", "aria-label": `Remove filter ${c.label}`, onclick: () => { qInput.value = dropChip(qInput.value, c); render(); } }, c.label, h("span", { class: "x", "aria-hidden": "true" }, "×"))));
  const t0 = performance.now();
  const hideSeen = (await kvGet<boolean>(HIDE_KEY)) === true;
  const seen = hideSeen ? await getSeen() : {};
  const meaning = (await isOn()) && (await kvGet<boolean>("semantic.match")) !== false;
  let hits = index.search(p.text, p.filters, 200);
  if (meaning && p.text.trim()) {
    const allowed = new Set(hits.map((x) => x.chat.id));
    const filtered = p.chips.length ? (c: { id: string }) => allowed.has(c.id) : () => true;   // keep chip filters exact
    hits = await meaningHits(p.text, hits, filtered).catch(() => hits);
  }
  let groups = groupHits(hits, 3);
  const hidden = hideSeen ? groups.filter((g) => seen[g.chat.id]).length : 0;
  if (hideSeen) groups = groups.filter((g) => !seen[g.chat.id]);
  groups = groups.slice(0, 40);
  const ms = Math.max(1, Math.round(performance.now() - t0));
  if (!q.trim()) {
    put(h("div", {}, h("h1", {}, "Your vault"), h("p", { class: "muted" }, `${plural(chats.length, "chat")} from ${new Set(chats.map((c) => c.site)).size} AI sites. Search by words, a site ("from claude") or a time ("last week").`)));
  }
  const seenBox = h("input", { type: "checkbox", checked: hideSeen }) as HTMLInputElement;
  seenBox.addEventListener("change", async () => { await kvSet(HIDE_KEY, seenBox.checked); render(); });
  const head = q.trim() ? h("div", { class: "res-head" },
    h("p", { class: "muted small", "aria-live": "polite" }, groups.length
      ? `${plural(groups.length, "chat")} · ${plural(groups.reduce((n, g) => n + g.total, 0), "matching message")} · ${ms} ms${hidden ? ` · ${hidden} opened before, hidden` : ""}`
      : hidden ? `Only chats you've opened before match. Untick "Hide chats I've opened" to see them.` : "No matches. Try fewer words, or remove a filter."),
    h("div", { class: "row" }, (await isOn()) ? meaningBox(meaning) : null, h("label", { class: "row small" }, seenBox, h("span", {}, "Hide chats I've opened")))) : null;
  const list = h("ul", { class: "results" }, ...groups.map((g) => h("li", {}, groupCard(g))));
  put(chips, head, q.trim() || groups.length ? list : null);
}

const HIDE_KEY = "reading.hideSeen";
function meaningBox(on: boolean) {
  const b = h("input", { type: "checkbox", checked: on }) as HTMLInputElement;
  b.addEventListener("change", async () => { await kvSet("semantic.match", b.checked); render(); });
  return h("label", { class: "row small", title: "Also finds chats that mean the same thing in other words" }, b, h("span", {}, "Match meaning"));
}
function groupCard(g: ChatGroup) {
  const id = encodeURIComponent(g.chat.id);
  return h("article", { class: "card group" },
    h("div", { class: "meta" }, siteBadge(g.chat.site), h("span", {}, day(g.chat.updatedAt)), g.chat.pinned ? h("span", {}, "Pinned") : null,
      g.total > g.hits.length ? h("span", {}, `${g.total} matches`) : null),
    h("h3", {}, h("a", { href: `#chat/${id}` }, g.chat.title)),
    ...g.hits.map((hit) => {
      const ctx = h("ol", { class: "ctx", hidden: true }, ...around(hit.chat, hit.i, 2).map((m) =>
        h("li", { class: m.hit ? "on" : "" }, h("a", { href: `#chat/${id}/${m.i}` }, h("span", { class: "who" }, m.role === "user" ? "You" : "AI"), markTerms(h("span", {}, snippet(m.text, hit.terms, 160)), hit.terms)))));
      const more = h("button", { class: "linkish small", type: "button", "aria-expanded": "false" }, "Show the messages around it");
      more.addEventListener("click", () => { const open = ctx.hidden; ctx.hidden = !open; more.setAttribute("aria-expanded", String(open)); more.textContent = open ? "Hide the messages around it" : "Show the messages around it"; });
      return h("div", { class: "hit-row" },
        h("a", { class: "hit", href: `#chat/${id}/${hit.i}` },
          hit.prompt ? h("p", { class: "q" }, `You: ${firstLine(hit.prompt, 140)}`) : null,
          markTerms(h("p", { class: "a" }, snippet(hit.answer || hit.prompt, hit.terms)), hit.terms)),
        more, ctx);
    }));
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

