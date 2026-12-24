// One search result: a card per chat (an option of the results list), its best matching places with every searched word
// marked, the messages around a place (built only when opened), and the empty-vault card.
import * as db from "../../../lib/db";
import { demoChats } from "../../../lib/demo";
import { highlightTerms } from "../../../lib/highlight";
import type { ResultGroup, ResultHit } from "../../../lib/hybrid";
import { firstLine, SITE_NAMES } from "../../../lib/model";
import { around, snippet } from "../../../lib/search";
import { reload, render } from "../state";
import { day, h, icon, markTerms, safely, siteBadge } from "../ui";

/** The address of one message in a saved chat: the chat screen opens there, scrolls to it and highlights it. */
export const messageHref = (chatId: string, i: number) => `#chat/${encodeURIComponent(chatId)}/${i}`;

const TAG: Record<string, string> = { meaning: "Similar meaning", both: "Words and meaning" };

/** The card for one chat. `id` is the option's id (the search box points at it with aria-activedescendant). */
export function groupCard(g: ResultGroup, query: string, id: string): HTMLElement {
  const c = g.chat;
  const terms = highlightTerms(g.hits.flatMap((x) => x.terms), query);
  const href = c.messages.length ? messageHref(c.id, g.hits[0]?.i ?? 0) : `#chat/${encodeURIComponent(c.id)}`;
  return h("li", { role: "option", id, "aria-selected": "false", "data-href": href, "data-url": c.url || undefined, "data-chat": c.id },
    h("article", { class: "card group" },
      h("div", { class: "meta" }, siteBadge(c.site), h("span", {}, day(c.updatedAt)), c.pinned ? h("span", {}, "Pinned") : null,
        g.total > g.hits.length ? h("span", {}, `${g.total} places`) : null,
        g.why !== "words" ? h("span", { class: "why", title: "Found by what it means, not only by the exact words" }, TAG[g.why]) : null),
      h("h3", {}, markTerms(h("a", { href }, c.title), terms)),
      ...g.hits.map((hit) => hitRow(hit, terms)),
      c.url ? h("p", { class: "small orig" }, h("a", { href: c.url, target: "_blank", rel: "noopener noreferrer" }, `Open original chat in ${SITE_NAMES[c.site]}`)) : null));
}

function hitRow(hit: ResultHit, terms: string[]): HTMLElement {
  const c = hit.chat;
  const m = c.messages[hit.i];
  const mine = m?.role === "user";
  const text = hit.why === "meaning" && hit.passage ? hit.passage : (m?.text ?? hit.answer);
  const line = markTerms(h("p", { class: "a" }, `${mine ? "You: " : ""}${snippet(text, terms, 180, c.title)}`), terms);
  // the messages around a place are drawn only when asked for: most results are never expanded, and drawing them all
  // used to cost more than the search itself on a big vault
  const ctx = h("ol", { class: "ctx", hidden: true });
  const more = h("button", { class: "linkish small", type: "button", "aria-expanded": "false" }, "Show the messages around it");
  more.addEventListener("click", () => {
    const open = ctx.hidden;
    if (open && !ctx.childElementCount) ctx.append(...around(c, hit.i, 2).map((x) =>
      h("li", { class: x.hit ? "on" : "" }, h("a", { href: messageHref(c.id, x.i) }, h("span", { class: "who" }, x.role === "user" ? "You" : "AI"), markTerms(h("span", {}, snippet(x.text, terms, 160)), terms)))));
    ctx.hidden = !open;
    more.setAttribute("aria-expanded", String(open));
    more.textContent = open ? "Hide the messages around it" : "Show the messages around it";
  });
  return h("div", { class: "hit-row" },
    h("a", { class: "hit", href: messageHref(c.id, hit.i), title: "Open the saved chat at this message" },
      !mine && hit.prompt ? markTerms(h("p", { class: "q" }, `You asked: ${firstLine(hit.prompt, 140)}`), terms) : null, line),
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
