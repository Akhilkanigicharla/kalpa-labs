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
