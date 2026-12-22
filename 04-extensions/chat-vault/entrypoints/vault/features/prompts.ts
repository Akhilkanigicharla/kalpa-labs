// Features 6 (prompt kit), 7 (carry a chat to another AI), 15 (flashcards).
import "../../../assets/f-prompts.css";
import { buildHandoff, type Mode } from "../../../lib/handoff";
import { sendToAI, sentWords } from "../../../lib/insert";
import { type Chat, SITE_IDS, SITE_NAMES, type SiteId } from "../../../lib/model";
import { chatActions } from "../hooks";
import { isPro } from "../state";
import { h, plural, toast } from "../ui";

// ---------- carry a chat to another AI (Pro): a hand-over note put into a new chat there, for the person to send
chatActions.push((c) => h("button", { class: "btn small", type: "button", onclick: () => carryDialog(c) }, "Continue in another AI"));
function carryDialog(c: Chat) {
  const to = h("select", { "aria-label": "Continue in" }, ...SITE_IDS.filter((s) => s !== c.site).map((s) => h("option", { value: s }, SITE_NAMES[s]))) as HTMLSelectElement;
  const mode = h("select", { "aria-label": "What to include" }, h("option", { value: "key" }, "The whole chat (shortened to fit)"), h("option", { value: "last" }, "Only the last 8 messages")) as HTMLSelectElement;
  const info = h("p", { class: "small muted", "aria-live": "polite" });
  const prev = h("pre", { class: "carry-preview" });
  const draw = () => { const r = buildHandoff(c, to.value as SiteId, mode.value as Mode); prev.textContent = r.text; info.textContent = `${r.text.length.toLocaleString()} characters · ${plural(r.used, "message")} of ${r.total}${r.trimmed ? " · long answers shortened to fit" : ""}`; };
  to.addEventListener("change", draw); mode.addEventListener("change", draw); draw();
  const pro = isPro();
  const go = h("button", { class: "btn primary", type: "button", disabled: !pro }, "Open and paste");
  const dlg = h("dialog", { class: "carry", "aria-labelledby": "carryT" },
    h("h2", { id: "carryT" }, "Continue this chat in another AI"),
    h("p", { class: "small" }, "Opens a new chat there with this conversation in the message box. Nothing is sent until you press send."),
    h("div", { class: "row" }, to, mode), info, prev,
    pro ? null : h("p", { class: "pro-note small" }, "Carrying chats between AIs is part of Pro. ", h("a", { href: "#pro" }, "See Pro")),
    h("div", { class: "row" }, go, h("button", { class: "btn", type: "button", onclick: () => dlg.close() }, "Cancel"))) as HTMLDialogElement;
  go.addEventListener("click", async () => { const site = to.value as SiteId; const how = await sendToAI(site, prev.textContent ?? ""); dlg.close(); toast(sentWords(site, how)); });
  dlg.addEventListener("close", () => dlg.remove());
  document.body.append(dlg); dlg.showModal();
}

// ---------- feature 15: flashcards from saved answers (10 free; unlimited and export on Pro)
import { allCards, dueCards, FREE_CARDS, makeCard, putCard, removeCard, review, toAnkiCsv, toCsv } from "../../../lib/cards";
import type { Card } from "../../../lib/model";
import { msgExtras, nav, routes } from "../hooks";
import { render } from "../state";
import { download, put } from "../ui";

nav.push({ id: "cards", label: "Flashcards", icon: '<rect x="3" y="6" width="14" height="12" rx="2"/><path d="M7 4h12a2 2 0 0 1 2 2v10"/>' });
msgExtras.push((c, m, i) => {
  if (m.role !== "assistant" || c.sealed) return null;
  const b = h("button", { class: "linkish small", type: "button" }, "Make a flashcard");
  b.addEventListener("click", async () => {
    const cards = await allCards();
    if (cards.some((k) => k.chatId === c.id && k.msgKey === m.key)) { toast("Already a flashcard. Review it under Flashcards."); return; }
    if (!isPro() && cards.length >= FREE_CARDS) { toast(`Free has ${FREE_CARDS} flashcards. Pro has as many as you like.`); location.hash = "#pro"; return; }
    const k = makeCard(c, i);
    if (!k) return;
    await putCard(k); b.textContent = "Flashcard made"; b.disabled = true;
    toast("Flashcard made. Review it under Flashcards.", { undo: async () => { await removeCard(k.id); b.textContent = "Make a flashcard"; b.disabled = false; } });
  });
  return b;
});

routes.cards = async () => {
  const cards = await allCards();
  const due = dueCards(cards);
  const pro = isPro();
  put(h("h1", {}, "Flashcards"),
    h("p", { class: "muted" }, "Turn answers worth remembering into cards, and review them a little each day. The schedule spaces them out as you learn."),
    h("div", { class: "row fc-stats" }, h("span", {}, plural(cards.length, "card")), h("span", {}, `${due.length} due now`),
      h("button", { class: "btn small", type: "button", disabled: !cards.length, onclick: () => { if (pro) download("flashcards-anki.csv", toAnkiCsv(cards), "text/csv"); else location.hash = "#pro"; } }, "Export for Anki"),
      h("button", { class: "btn small", type: "button", disabled: !cards.length, onclick: () => { if (pro) download("flashcards.csv", toCsv(cards), "text/csv"); else location.hash = "#pro"; } }, "Export CSV"),
      pro ? null : h("span", { class: "small muted" }, `${cards.length} of ${FREE_CARDS} on Free; export is Pro`)));
  if (!cards.length) { put(h("div", { class: "card empty" }, h("h2", {}, "No flashcards yet"), h("p", {}, "Open any saved chat and press \u201cMake a flashcard\u201d under an answer. Starred answers are a good place to start."), h("a", { class: "btn", href: "#starred" }, "See starred answers"))); return; }
  if (!due.length) { const next = Math.min(...cards.map((k) => k.due)); put(h("div", { class: "card empty" }, h("h2", {}, "All done for now"), h("p", {}, `Next card is due ${new Date(next).toLocaleString()}.`))); return; }
  const stage = h("section", { class: "card fc", "aria-live": "polite" });
  put(stage);
  let k = 0;
  const show = (card: Card, flipped: boolean) => {
    stage.replaceChildren(h("p", { class: "small muted" }, `Card ${k + 1} of ${due.length}`), h("div", { class: "fc-front" }, card.front),
      flipped ? h("div", { class: "fc-back" }, card.back) : h("button", { class: "btn primary", type: "button", onclick: () => show(card, true) }, "Show answer (Space)"),
      flipped ? h("div", { class: "row fc-grades" }, ...([[1, "Again"], [2, "Hard"], [3, "Good"], [4, "Easy"]] as const).map(([g, l]) => h("button", { class: `btn${g === 3 ? " primary" : ""}`, type: "button", onclick: () => grade(card, g) }, `${l} (${g})`))) : "",
      h("a", { class: "small", href: `#chat/${encodeURIComponent(card.chatId)}` }, "Open the chat"));
    stage.dataset.flipped = String(flipped);
  };
  const grade = async (card: Card, g: 1 | 2 | 3 | 4) => {
    await putCard(review(card, g));
    k++;
    if (k < due.length) show(due[k]!, false);
    else { document.removeEventListener("keydown", keys); stage.replaceChildren(h("h2", {}, "Done for today"), h("p", {}, `You reviewed ${plural(due.length, "card")}.`), h("button", { class: "btn", type: "button", onclick: () => render() }, "Back to cards")); }
  };
  const keys = (e: KeyboardEvent) => {
    if (!stage.isConnected) { document.removeEventListener("keydown", keys); return; }
    if (/^(INPUT|TEXTAREA|SELECT)$/.test((e.target as HTMLElement).tagName)) return;
    const card = due[k]; if (!card) return;
    if (e.key === " " && stage.dataset.flipped !== "true") { e.preventDefault(); show(card, true); }
    else if (stage.dataset.flipped === "true" && /^[1-4]$/.test(e.key)) void grade(card, Number(e.key) as 1 | 2 | 3 | 4);
  };
  document.addEventListener("keydown", keys);
  show(due[0]!, false);
};
