// library screen of the vault.
import * as db from "../../../lib/db";
import { firstLine, type Prompt, } from "../../../lib/model";
import { chats, isPro, render, } from "../state";
import { day, h, icon, main, plural, put, siteBadge, STAR, toast, } from "../ui";
import { FREE } from "../../../lib/pro";

// ---------- starred answers
export function viewStarred() {
  const items = chats.flatMap((c) => c.messages.map((m, i) => ({ c, m, i })).filter((x) => x.m.starred));
  put(h("h1", {}, "Starred answers"), h("p", { class: "muted" }, "Answers you starred, from every AI site. Star one with the ☆ next to any answer."));
  if (!items.length) { main.append(h("div", { class: "card empty" }, icon(STAR), h("p", {}, "No starred answers yet. Open a chat and tap the star next to an answer you'll want again."))); return; }
  put(h("ul", { class: "results" }, ...items.map(({ c, m, i }) => h("li", {}, h("a", { class: "hit", href: `#chat/${encodeURIComponent(c.id)}/${i}` }, h("div", { class: "card" },
    h("div", { class: "meta" }, siteBadge(c.site), h("span", {}, day(m.ts ?? c.updatedAt))), h("h3", {}, c.title),
    c.messages[i - 1]?.role === "user" ? h("p", { class: "q" }, `You: ${firstLine(c.messages[i - 1]!.text, 140)}`) : null,
    h("p", { class: "a" }, firstLine(m.text, 220))))))));
}

// ---------- code snippet library (Pro; Free shows the 10 newest)
export function viewSnippets() {
  const all = chats.flatMap((c) => c.messages.flatMap((m, i) => m.code.map((k) => ({ c, i, ...k, ts: m.ts ?? c.updatedAt })))).sort((a, b) => b.ts - a.ts);
  const langs = [...new Set(all.map((s) => s.lang))].sort();
  const langSel = h("select", { "aria-label": "Language" }, h("option", { value: "" }, "All languages"), ...langs.map((l) => h("option", { value: l }, l)));
  const find = h("input", { type: "text", placeholder: "Find in code…", "aria-label": "Find in code" }) as HTMLInputElement;
  const list = h("div", { class: "stack" });
  const draw = () => {
    const q = find.value.toLowerCase();
    let shown = all.filter((s) => (!langSel.value || s.lang === langSel.value) && (!q || s.code.toLowerCase().includes(q)));
    const capped = !isPro() && shown.length > FREE.snippets;
    if (!isPro()) shown = shown.slice(0, FREE.snippets);
    list.replaceChildren(...shown.map((s) => {
      const pre = h("pre", {}, h("code", {}, s.code));
      const b = h("button", { class: "btn small", type: "button" }, "Copy");
      b.addEventListener("click", async () => { await navigator.clipboard.writeText(s.code); b.textContent = "Copied"; setTimeout(() => { b.textContent = "Copy"; }, 1500); });
      return h("div", { class: "card snip" }, h("div", { class: "row", style: "justify-content:space-between" }, h("div", { class: "meta" }, h("strong", {}, s.lang), siteBadge(s.c.site), h("a", { href: `#chat/${encodeURIComponent(s.c.id)}/${s.i}` }, firstLine(s.c.title, 50))), b), pre);
    }), capped ? h("p", { class: "notice" }, `Free shows your ${FREE.snippets} newest code blocks. `, h("a", { href: "#pro" }, "Pro searches every one.")) : "");
    if (!all.length) list.replaceChildren(h("div", { class: "card empty" }, h("p", {}, "Code from your chats shows up here automatically, ready to copy.")));
  };
  let t = 0;
  find.addEventListener("input", () => { clearTimeout(t); t = window.setTimeout(draw, 300); });   // debounced (UX pattern 7)
  langSel.addEventListener("change", draw);
  put(h("h1", {}, "Code"), h("p", { class: "muted" }, `${plural(all.length, "code block")} from your chats.`, isPro() ? "" : " ", isPro() ? null : h("span", { class: "lock" }, "Pro")), h("div", { class: "row", style: "margin:10px 0" }, find, langSel), list);
  draw();
}

// ---------- prompt library
export async function viewPrompts() {
  const prompts = await db.allPrompts();
  const text = h("textarea", { placeholder: "Write or paste a prompt you use often…", "aria-label": "New prompt" }) as HTMLTextAreaElement;
  const err = h("p", { class: "field-error", hidden: true });
  const save = h("button", { class: "btn primary", type: "button" }, "Save prompt");
  save.addEventListener("click", async () => {
    if (!text.value.trim()) { err.hidden = false; err.textContent = "Write the prompt first."; return; }
    if (!isPro() && prompts.length >= FREE.prompts) { err.hidden = false; err.textContent = `Free keeps ${FREE.prompts} prompts. Pro keeps as many as you like.`; return; }
    await db.savePrompt({ text: text.value.trim() }); localStorage.removeItem("acv-draft"); render(); toast("Prompt saved.");
  });
  text.value = localStorage.getItem("acv-draft") ?? "";   // autosave the draft (UX pattern 6)
  text.addEventListener("input", () => localStorage.setItem("acv-draft", text.value));
  put(h("h1", {}, "Prompts"), h("p", { class: "muted" }, "Keep the prompts that work, and copy them into any AI site."),
    h("div", { class: "card stack" }, text, err, h("div", { class: "row" }, save, h("span", { class: "small muted" }, isPro() ? "" : `${prompts.length} of ${FREE.prompts} on Free`))),
    h("ul", { class: "results", style: "margin-top:16px" }, ...prompts.map((p: Prompt) => {
      const copy = h("button", { class: "btn small", type: "button" }, "Copy");
      copy.addEventListener("click", async () => { await navigator.clipboard.writeText(p.text); await db.savePrompt({ ...p, usedAt: Date.now() }); copy.textContent = "Copied"; });
      const del = h("button", { class: "btn small danger", type: "button" }, "Delete");
      del.addEventListener("click", async () => { await db.removePrompt(p.id); render(); toast("Prompt deleted.", { undo: async () => { await db.savePrompt(p); render(); } }); });
      return h("li", { class: "card" }, h("h3", { style: "font:600 16px var(--f-body)" }, p.title), h("p", { class: "small", style: "white-space:pre-wrap" }, p.text.length > 400 ? `${p.text.slice(0, 400)}…` : p.text), h("div", { class: "row" }, copy, del));
    })));
}

