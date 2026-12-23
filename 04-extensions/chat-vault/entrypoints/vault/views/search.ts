// search screen of the vault: keyword results at once, meaning results merged in when ready (lib/hybrid.ts), one card per
// chat with the best matching passage, and a link that opens the saved chat at that exact message.
import "../../../assets/f-search.css";
import * as db from "../../../lib/db";
import { kvGet, kvSet } from "../../../lib/db";
import { demoChats } from "../../../lib/demo";
import { fuse, type ResultGroup, type ResultHit, type Results } from "../../../lib/hybrid";
import { firstLine, SITE_NAMES } from "../../../lib/model";
import { around, dropChip, parseQuery, snippet } from "../../../lib/search";
import { getSeen } from "../../../lib/seen";
import { chats, index, reload, render } from "../state";
import { day, h, icon, markTerms, plural, put, qInput, safely, siteBadge } from "../ui";
import { currentStatus, isOn, meaningQuery, passageText, refresh } from "../meaning";
import { meaningCard } from "./search-meaning";
import { recentSection } from "./recent";

/** The address of one message in a saved chat: the chat screen opens there, scrolls to it and highlights it. */
export const messageHref = (chatId: string, i: number) => `#chat/${encodeURIComponent(chatId)}/${i}`;

let drawn = 0;   // the newest search drawn; an older meaning answer arriving late is ignored
const HIDE_KEY = "reading.hideSeen";

export async function viewSearch() {
  const q = qInput.value;
  const p = parseQuery(q);
  if (!chats.length) { put(emptyVault()); return; }
  const me = ++drawn;
  const chips = h("div", { class: "chips", "aria-label": "Filters found in your search" }, ...p.chips.map((c) =>
    h("button", { class: "chip", type: "button", "aria-label": `Remove filter ${c.label}`, onclick: () => { qInput.value = dropChip(qInput.value, c); render(); } }, c.label, h("span", { class: "x", "aria-hidden": "true" }, "×"))));
  const t0 = performance.now();
  const hideSeen = (await kvGet<boolean>(HIDE_KEY)) === true;
  const seen = hideSeen ? await getSeen() : {};
  const on = await isOn();
  const kw = index.find(p.text, p.filters, 200);
  const ms = Math.max(1, Math.round(performance.now() - t0));
  if (!q.trim()) {
    put(h("div", {}, h("h1", {}, "Your vault"), h("p", { class: "muted" }, `${plural(chats.length, "chat")} from ${new Set(chats.map((c) => c.site)).size} AI sites. Search by words, a site ("from claude") or a time ("last week").`)), recentSection(5));
  }
  const seenBox = h("input", { type: "checkbox", checked: hideSeen }) as HTMLInputElement;
  seenBox.addEventListener("change", async () => { await kvSet(HIDE_KEY, seenBox.checked); render(); });
  const status = h("p", { class: "muted small", "aria-live": "polite" });
  const head = q.trim() ? h("div", { class: "res-head" }, status, h("div", { class: "row" }, h("label", { class: "row small" }, seenBox, h("span", {}, "Hide chats I've opened")))) : null;
  const box = h("div", { class: "res-box" });
  const draw = (r: Results, waiting: boolean) => {
    let groups = r.groups;
    const hidden = hideSeen ? groups.filter((g) => seen[g.chat.id]).length : 0;
    if (hideSeen) groups = groups.filter((g) => !seen[g.chat.id]);
    groups = groups.slice(0, 40);
    const msgs = groups.reduce((n, g) => n + g.total, 0);
    status.textContent = !q.trim() ? "" : groups.length
      ? `${plural(groups.length, "chat")} · ${plural(msgs, r.mode === "closest" ? "close message" : "matching message")} · ${ms} ms${waiting ? " · checking meaning…" : ""}${hidden ? ` · ${hidden} opened before, hidden` : ""}`
      : hidden ? `Only chats you've opened before match. Untick "Hide chats I've opened" to see them.` : waiting ? "No chat has these words · checking meaning…" : "No matches. Try fewer words, or remove a filter.";
    const note = q.trim() && r.mode === "closest" && groups.length ? h("div", { class: "closest-note" },
      h("h2", {}, "Closest matches"),
      h("p", { class: "small muted" }, r.meaning ? "No chat has all of these words. These come closest: they share some of your words or mean something similar." : "No chat has all of these words. These have some of them.")) : null;
    box.replaceChildren(...[note, q.trim() || groups.length ? h("ul", { class: "results" }, ...groups.map((g) => h("li", {}, groupCard(g)))) : null].filter((x) => x !== null) as HTMLElement[]);
  };
  draw(fuse(index, kw, null, p.filters), on && !!p.text.trim());
  put(chips, head, box, await meaningCard(!q.trim() || !kw.exact || kw.hits.length === 0));
  if (on && p.text.trim()) {
    // meaning results merge in when the model answers (it may still be learning: what it has learned is searched)
    try {
      if (currentStatus().phase === "off") await refresh();
      const m = await meaningQuery(p.text);
      if (me !== drawn) return;
      draw(fuse(index, kw, m, p.filters, { passage: (id) => passageText((x) => index.chat(x), id) }), false);
    } catch { if (me === drawn) draw(fuse(index, kw, null, p.filters), false); }
  }
}

const TAG: Record<string, string> = { meaning: "Similar meaning", both: "Words and meaning" };
function groupCard(g: ResultGroup) {
  const c = g.chat;
  return h("article", { class: "card group" },
    h("div", { class: "meta" }, siteBadge(c.site), h("span", {}, day(c.updatedAt)), c.pinned ? h("span", {}, "Pinned") : null,
      g.total > g.hits.length ? h("span", {}, `${g.total} places`) : null, g.why !== "words" ? h("span", { class: "why", title: "Found by what it means, not only by the exact words" }, TAG[g.why]) : null),
    h("h3", {}, h("a", { href: c.messages.length ? messageHref(c.id, g.hits[0]?.i ?? 0) : `#chat/${encodeURIComponent(c.id)}` }, c.title)),
    ...g.hits.map((hit) => hitRow(hit)),
    c.url ? h("p", { class: "small orig" }, h("a", { href: c.url, target: "_blank", rel: "noopener noreferrer" }, `Open original chat in ${SITE_NAMES[c.site]}`)) : null);
}

function hitRow(hit: ResultHit) {
  const c = hit.chat;
  const m = c.messages[hit.i];
  const mine = m?.role === "user";
  const text = hit.why === "meaning" && hit.passage ? hit.passage : (m?.text ?? hit.answer);
  const line = markTerms(h("p", { class: "a" }, `${mine ? "You: " : ""}${snippet(text, hit.terms, 180, c.title)}`), hit.terms);
  const ctx = h("ol", { class: "ctx", hidden: true }, ...around(c, hit.i, 2).map((x) =>
    h("li", { class: x.hit ? "on" : "" }, h("a", { href: messageHref(c.id, x.i) }, h("span", { class: "who" }, x.role === "user" ? "You" : "AI"), markTerms(h("span", {}, snippet(x.text, hit.terms, 160)), hit.terms)))));
  const more = h("button", { class: "linkish small", type: "button", "aria-expanded": "false" }, "Show the messages around it");
  more.addEventListener("click", () => { const open = ctx.hidden; ctx.hidden = !open; more.setAttribute("aria-expanded", String(open)); more.textContent = open ? "Hide the messages around it" : "Show the messages around it"; });
  return h("div", { class: "hit-row" },
    h("a", { class: "hit", href: messageHref(c.id, hit.i), title: "Open the saved chat at this message" },
      !mine && hit.prompt ? h("p", { class: "q" }, `You asked: ${firstLine(hit.prompt, 140)}`) : null, line),
    more, ctx);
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
