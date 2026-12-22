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
