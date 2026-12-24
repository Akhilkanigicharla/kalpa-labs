// The slim bar under the header while meaning search gets ready: "Learning your chats for meaning search: 1,240 of
// 5,000". It lives outside the screens, so it stays while the person moves around the vault. The learning itself runs
// in the meaning-search document (entrypoints/meaning), which goes on when this tab is hidden and picks up where it
// stopped after a restart (lib/indexer.ts); a hidden tab only stops redrawing the bar until it is seen again.
import { barText } from "../../lib/meaning-bar";
import type { MeaningStatus } from "../../lib/semantic";
import { isOn, onStatus, refresh } from "./meaning";
import { h } from "./ui";

export async function installLearnBar() {
  // the line runs along the header's lower edge; the words float in a small pill (fixed, so nothing below moves)
  const text = h("div", { class: "lb-text", role: "status", "aria-live": "polite", hidden: true, title: "Counted in passages: short pieces of your chats. Search works meanwhile; results already include what is learned." });
  const fill = h("span", { class: "lb-fill" });
  const bar = h("div", { class: "learn-bar", "aria-hidden": "true", hidden: true }, h("span", { class: "lb-track" }, fill));
  document.querySelector(".top")?.append(bar);
  document.body.append(text);
  let latest: MeaningStatus | null = null;
  const draw = () => {
    if (!latest || document.hidden) return;
    const b = barText(latest);
    bar.hidden = text.hidden = !b;
    if (!b) return;
    text.textContent = b.text;
    fill.style.width = `${b.pct}%`;
    bar.dataset.phase = latest.phase;
  };
  onStatus((s) => { latest = s; draw(); });
  document.addEventListener("visibilitychange", draw);
  // a vault opened after a restart wakes the meaning document, which resumes learning by itself
  if (await isOn()) await refresh().catch(() => {});
}
