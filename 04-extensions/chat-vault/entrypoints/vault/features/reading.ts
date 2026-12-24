// Features 2 (exact-message jump), 10 (meaning search), 13 (versions), 14 (related chats).
import "../../../assets/f-reading.css";
import { wordDiff } from "../../../lib/diff";
import { SITE_NAMES } from "../../../lib/model";
import { relatedChats } from "../../../lib/related";
import { chatBottom, msgExtras } from "../hooks";
import { chats, isPro } from "../state";
import { day, h, plural, siteBadge } from "../ui";

// ---------- feature 13: earlier versions of a regenerated answer (always kept; Pro to view)
msgExtras.push((_c, m) => {
  const vs = m.versions;
  if (!vs?.length) return null;
  const d = h("details", { class: "versions" }, h("summary", {}, `${plural(vs.length, "earlier answer")} to this question`));
  if (!isPro()) { d.append(h("p", { class: "small" }, "Kept safely. Seeing earlier answers side by side is part of Pro. ", h("a", { href: "#pro" }, "See Pro"))); return d; }
  d.addEventListener("toggle", () => {
    if (!d.open || d.dataset.drawn) return;
    d.dataset.drawn = "1";
    [...vs].reverse().forEach((v, i) => {
      const body = h("p", { class: "ver-diff" }, ...wordDiff(v.text, m.text).map((p) => (p.k === "same" ? p.t : h(p.k === "add" ? "ins" : "del", {}, p.t))));
      d.append(h("div", { class: "ver" }, h("p", { class: "small muted" }, `Version ${vs.length - i} · ${day(v.at)} · `, h("ins", {}, "added"), " / ", h("del", {}, "removed"), " compared with the answer above"), body));
    });
  });
  return d;
});

// ---------- feature 14: related chats (free)
chatBottom.push((c) => {
  if (c.sealed) return null;
  const r = relatedChats(c, chats);
  if (!r.length) return null;
  return h("section", { class: "card related" }, h("h2", {}, "Related chats"),
    h("ul", {}, ...r.map((x) => h("li", {}, h("a", { href: `#chat/${encodeURIComponent(x.chat.id)}` }, x.chat.title),
      h("div", { class: "meta" }, siteBadge(x.chat.site), h("span", {}, day(x.chat.updatedAt)), x.shared.length ? h("span", { class: "muted" }, `shares: ${x.shared.join(", ")}`) : null)))),
    h("p", { class: "small muted" }, `Matched by topic on this computer, across ${Object.keys(SITE_NAMES).length} AI sites.`));
});

// ---------- feature 10: meaning search (opt-in)
import { learn, turnOff, turnOn, isOn } from "../meaning";
import { onBoot, settingsSections } from "../hooks";
import { onReload } from "../state";
import { toast } from "../ui";

let learnTimer = 0;
const learnSoon = () => { clearTimeout(learnTimer); learnTimer = window.setTimeout(() => void learn().catch(() => {}), 4000); };
onBoot.push(() => { onReload(learnSoon); learnSoon(); });
settingsSections.push(async () => {
  const on = await isOn();
  const msg = h("p", { class: "small", "aria-live": "polite" });
  const sec = h("section", { class: "card stack" }, h("h2", {}, "Meaning search"),
    h("p", { class: "small" }, "Finds chats that mean the same thing in other words, like \u201cspeed up my database\u201d finding a chat about Postgres indexes. A language model file (about 123 MB, downloaded once from Hugging Face) runs on this computer; your chats never leave it."), msg);
  if (!isPro()) { sec.append(h("div", { class: "pro-note" }, h("p", { class: "small" }, "Meaning search is part of Pro."), h("a", { class: "btn small", href: "#pro" }, "See Pro"))); return sec; }
  if (!on) {
    const b = h("button", { class: "btn small primary", type: "button" }, "Turn on meaning search");
    b.addEventListener("click", async () => {
      b.disabled = true;
      try { await turnOn((t) => { msg.textContent = t; }); msg.textContent = "Learning your chats in the background…"; await learn((d, t) => { msg.textContent = `Learning your chats: ${d.toLocaleString()} of ${t.toLocaleString()} messages`; }); msg.textContent = "Done. Tick \u201cMatch meaning\u201d on any search."; toast("Meaning search is on."); }
      catch (e) { msg.textContent = (e as Error).message === "not-allowed" ? "Chrome needs your OK to download the model from Hugging Face." : "Couldn't set it up. Nothing was changed; try again."; b.disabled = false; }
    });
    sec.append(b);
  } else {
    sec.append(h("div", { class: "row" },
      h("button", { class: "btn small", type: "button", onclick: async () => { msg.textContent = "Checking for new chats…"; await learn((d, t) => { msg.textContent = `Learning: ${d} of ${t}`; }).catch(() => { msg.textContent = "Couldn't run the model on this computer."; }); if (!msg.textContent?.startsWith("Couldn't")) msg.textContent = "Up to date."; } }, "Learn new chats now"),
      h("button", { class: "btn small danger", type: "button", onclick: async () => { if (!confirm("Turn off meaning search and remove what it learned? Your chats stay. You can turn it on again later.")) return; await turnOff(); toast("Meaning search is off and its data removed."); } }, "Turn off and remove")));
  }
  return sec;
});
