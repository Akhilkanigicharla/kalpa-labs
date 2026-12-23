// The "Search by meaning" card on the search screen: what it does, how big the one-time download is, a progress bar with
// Cancel while it downloads, and how far it has got learning the chats. Free for everyone; nothing happens until the
// person presses the button.
import { kvGet, kvSet } from "../../../lib/db";
import { MODEL_MB, type MeaningStatus } from "../../../lib/semantic";
import { render } from "../state";
import { h } from "../ui";
import { cancelDownload, currentStatus, isOn, onStatus, refresh, turnOn } from "../meaning";

const DISMISSED = "meaning.dismissed";
const pct = (s: MeaningStatus) => (s.total ? Math.floor((s.done / s.total) * 100) : 0);
const mb = (n: number) => `${Math.round(n / 1e6)} MB`;

function body(s: MeaningStatus, offer: boolean): HTMLElement[] | null {
  if (s.phase === "downloading") {
    const bar = h("progress", { max: "100", value: String(pct(s)), "aria-label": "Download progress" });
    return [h("h2", {}, "Getting search by meaning ready"),
      h("p", { class: "small" }, s.total ? `Downloading the model: ${mb(s.done)} of ${mb(s.total)} (${pct(s)}%). You can keep searching by words meanwhile.` : "Starting the download…"),
      bar, h("div", { class: "row" }, h("button", { class: "btn small", type: "button", onclick: () => void cancelDownload().then(() => render()) }, "Cancel"))];
  }
  if (s.phase === "learning") {
    return [h("p", { class: "small" }, `Learning your chats for search by meaning: ${s.done.toLocaleString()} of ${s.total.toLocaleString()} passages (${pct(s)}%). Results already include what it has learned.`),
      h("progress", { max: "100", value: String(pct(s)), "aria-label": "Learning progress" })];
  }
  if (s.phase === "error") {
    return [h("h2", {}, "Search by meaning isn't ready"),
      h("p", { class: "small" }, /^checksum|size-mismatch/.test(s.error ?? "") ? "A downloaded file didn't match the published model, so it was thrown away. Try again." : "The download or the model stopped with an error. Nothing else was changed. Check your connection and try again."),
      h("div", { class: "row" }, h("button", { class: "btn small primary", type: "button", onclick: () => void start() }, "Try again"))];
  }
  if (s.phase !== "off" || !offer) return null;
  return [h("h2", {}, "Search by meaning"),
    h("p", { class: "small" }, "Also find chats that say the same thing in other words: \u201cbread recipe\u201d finds your sourdough chat, \u201cget my money back\u201d finds the refund email. Works in 50+ languages, including Hindi and Telugu."),
    h("p", { class: "small muted" }, `One download of about ${MODEL_MB} MB from Hugging Face, kept in this browser. The model runs on this computer: your chats and searches never leave it. Free. You can turn it off and remove it in Settings.`),
    h("div", { class: "row" },
      h("button", { class: "btn small primary", type: "button", onclick: () => void start() }, `Turn on (${MODEL_MB} MB)`),
      h("button", { class: "btn small", type: "button", onclick: async () => { await kvSet(DISMISSED, true); render(); } }, "Not now"))];
}

async function start() {
  try { await turnOn(); } catch { /* the card shows the state */ }
  render();
}

/** The card, or null when there is nothing to say. `offer`: show the offer (only where meaning would help). */
export async function meaningCard(offer = true): Promise<HTMLElement | null> {
  const on = await isOn();
  if (!on && (await kvGet<boolean>(DISMISSED)) === true) return null;
  const s = on ? await refresh().catch(() => currentStatus()) : currentStatus();
  const kids = body(s, offer);
  const card = h("section", { class: "card stack meaning-card", "aria-live": "polite" }, ...(kids ?? []));
  if (!kids && s.phase !== "downloading") return null;
  const un = onStatus((n) => {
    if (!card.isConnected) { un(); return; }
    if ((s.phase === "downloading" || s.phase === "learning") && n.phase === "ready") { un(); render(); return; }
    card.replaceChildren(...(body(n, offer) ?? []));
  });
  return card;
}
