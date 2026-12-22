// library screen of the vault.
import * as db from "../../../lib/db";
import { firstLine, type Prompt, } from "../../../lib/model";
import { chats, isPro, render, } from "../state";
import { day, download, h, icon, main, plural, put, siteBadge, STAR, toast, } from "../ui";
import { FREE } from "../../../lib/pro";
import { BRAND } from "../../../lib/brand";
import { SITE_IDS, SITE_NAMES, type SiteId } from "../../../lib/model";
import { sendToAI, sentWords } from "../../../lib/insert";
import { categories, deletePrompt, exportPrompts, fill, type KitPrompt, listPrompts, markUsed, parseBlanks, planImport, preview, putPrompt, searchPrompts, type Sort, sortPrompts, validate, type Values } from "../../../lib/promptkit";
import { minePrompts } from "../../../lib/promptmine";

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
  const all = await listPrompts();
  const room = isPro() ? Number.POSITIVE_INFINITY : Math.max(0, FREE.prompts - all.length);
  const q = h("input", { type: "search", placeholder: "Find a prompt", "aria-label": "Find a prompt" }) as HTMLInputElement;
  const cat = h("select", { "aria-label": "Category" }, h("option", { value: "" }, "All categories"), ...categories(all).map((c) => h("option", { value: c }, c)));
  const sort = h("select", { "aria-label": "Sort" }, h("option", { value: "recent" }, "Recently used"), h("option", { value: "most" }, "Most used"), h("option", { value: "az" }, "A to Z"), h("option", { value: "new" }, "Newest"));
  const list = h("ul", { class: "results pk-list" });
  const draw = () => {
    const shown = sortPrompts(searchPrompts(all, q.value, cat.value), sort.value as Sort);
    list.replaceChildren(...(shown.length ? shown.map(promptCard) : [h("li", { class: "card empty" }, all.length ? "No prompt matches." : "No prompts yet. Write one above, or save one of your repeated questions below.")]));
  };
  for (const el of [q, cat, sort]) el.addEventListener("input", draw);
  const fileIn = h("input", { type: "file", accept: ".json,application/json", hidden: true }) as HTMLInputElement;
  fileIn.addEventListener("change", async () => {
    const f = fileIn.files?.[0]; if (!f) return;
    try {
      const plan = planImport(await f.text(), all, room);
      for (const p of plan.add) await putPrompt(p);
      toast(`Added ${plural(plan.add.length, "prompt")}${plan.same ? `, ${plan.same} already here` : ""}${plan.overLimit ? `, ${plan.overLimit} over the free limit` : ""}.`);
      render();
    } catch { toast("That file isn't a list of prompts.", { bad: true }); }
  });
  put(h("h1", {}, "Prompts"),
    h("p", { class: "muted" }, "Keep the prompts that work. Leave blanks like {{name}} or {{tone|formal|casual}} and fill them in each time, then put the result straight into any AI."),
    editor(all, room),
    h("div", { class: "row pk-tools" }, q, cat, sort,
      h("button", { class: "btn small", type: "button", onclick: () => download(`${BRAND.name} prompts.json`, exportPrompts(all), "application/json") }, "Export"),
      h("button", { class: "btn small", type: "button", onclick: () => fileIn.click() }, "Import"), fileIn),
    list, await minedBlock(all, room));
  draw();
}

function editor(all: KitPrompt[], room: number, edit?: KitPrompt) {
  const title = h("input", { type: "text", placeholder: "Title (optional)", maxlength: "120", value: edit?.title ?? "", "aria-label": "Prompt title" }) as HTMLInputElement;
  const category = h("input", { type: "text", placeholder: "Category (optional)", maxlength: "40", value: edit?.category ?? "", list: "pk-cats", "aria-label": "Category" }) as HTMLInputElement;
  const text = h("textarea", { placeholder: "Write or paste a prompt… e.g. Rewrite this in a {{tone|friendly|formal}} tone: {{text}}", "aria-label": "Prompt" }) as HTMLTextAreaElement;
  text.value = edit?.text ?? localStorage.getItem("acv-draft") ?? "";
  const blanks = h("p", { class: "small muted", "aria-live": "polite" });
  const show = () => { const b = parseBlanks(text.value); blanks.textContent = b.length ? `Blanks: ${b.map((x) => x.name).join(", ")}` : "Tip: {{name}} makes a blank you fill in each time."; };
  text.addEventListener("input", () => { if (!edit) localStorage.setItem("acv-draft", text.value); show(); });
  show();
  const err = h("p", { class: "field-error", hidden: true });
  const save = h("button", { class: "btn primary", type: "button" }, edit ? "Save changes" : "Save prompt");
  save.addEventListener("click", async () => {
    if (!text.value.trim()) { err.hidden = false; err.textContent = "Write the prompt first."; return; }
    if (!edit && room <= 0) { err.hidden = false; err.textContent = `Free keeps ${FREE.prompts} prompts. Pro keeps as many as you like.`; return; }
    await putPrompt({ ...(edit ?? {}), title: title.value, category: category.value, text: text.value.trim() });
    if (!edit) localStorage.removeItem("acv-draft");
    render(); toast(edit ? "Saved." : "Prompt saved.");
  });
  return h("div", { class: "card stack pk-editor" }, h("div", { class: "row" }, title, category), text, blanks, err,
    h("datalist", { id: "pk-cats" }, ...categories(all).map((c) => h("option", { value: c }))),
    h("div", { class: "row" }, save, edit ? h("button", { class: "btn", type: "button", onclick: () => render() }, "Cancel") : null,
      h("span", { class: "small muted" }, isPro() ? "" : `${all.length} of ${FREE.prompts} on Free`)));
}

function promptCard(p: KitPrompt) {
  const li = h("li", { class: "card pk-card" });
  const blanks = parseBlanks(p.text);
  const del = h("button", { class: "btn small danger", type: "button" }, "Delete");
  del.addEventListener("click", async () => { await deletePrompt(p.id); render(); toast("Prompt deleted.", { undo: async () => { await putPrompt(p); render(); } }); });
  li.append(
    h("div", { class: "row", style: "justify-content:space-between" }, h("h3", {}, p.title), p.category ? h("span", { class: "tag" }, p.category) : null),
    h("p", { class: "small pk-text" }, p.text.length > 400 ? `${p.text.slice(0, 400)}…` : p.text),
    h("div", { class: "row" },
      h("button", { class: "btn small primary", type: "button", onclick: () => li.replaceChildren(useForm(p)) }, blanks.length ? "Fill in and use" : "Use"),
      h("button", { class: "btn small", type: "button", onclick: () => li.replaceChildren(editor([], 1, p)) }, "Edit"), del,
      p.uses ? h("span", { class: "small muted" }, `Used ${plural(p.uses, "time")}`) : null));
  return li;
}

/** Fill the blanks with a live preview, then copy it or put it into an AI site's message box. */
function useForm(p: KitPrompt) {
  const values: Values = {};
  const out = h("div", { class: "pk-preview", "aria-live": "polite" });
  const draw = () => out.replaceChildren(...preview(p.text, values).map((x) => ("text" in x ? x.text : h("mark", { class: x.filled ? "pk-filled" : "pk-empty" }, x.value || x.blank))));
  const fields = parseBlanks(p.text).map((b) => {
    const input = b.options?.length
      ? h("select", {}, ...b.options.map((o) => h("option", { value: o }, o))) as HTMLSelectElement
      : (b.name.length > 0 && /text|code|content|paste|body/i.test(b.name) ? h("textarea", { rows: "3" }) : h("input", { type: "text", value: b.default ?? "" })) as HTMLInputElement;
    if (b.options?.length) values[b.name] = b.options[0]!; else if (b.default) values[b.name] = b.default;
    input.addEventListener("input", () => { values[b.name] = (input as HTMLInputElement).value; draw(); });
    return h("label", { class: "stack small" }, h("span", {}, b.name), input);
  });
  draw();
  const site = h("select", { "aria-label": "Which AI" }, ...SITE_IDS.map((s) => h("option", { value: s }, SITE_NAMES[s])));
  const ready = () => { const v = validate(p.text, values); if (!v.ok) toast(`Fill in: ${v.missing.join(", ")}.`, { bad: true }); return v.ok; };
  return h("div", { class: "stack" }, h("h3", {}, p.title), ...fields, h("p", { class: "small muted" }, "Preview"), out,
    h("div", { class: "row" },
      h("button", { class: "btn primary small", type: "button", onclick: async () => { if (!ready()) return; const how = await sendToAI(site.value as SiteId, fill(p.text, values)); await markUsed(p); toast(sentWords(site.value as SiteId, how)); } }, "Put into"), site,
      h("button", { class: "btn small", type: "button", onclick: async () => { if (!ready()) return; await navigator.clipboard.writeText(fill(p.text, values)); await markUsed(p); toast("Copied."); } }, "Copy"),
      h("button", { class: "btn small", type: "button", onclick: () => render() }, "Close")));
}

async function minedBlock(all: KitPrompt[], room: number) {
  const mined = minePrompts(chats, all.map((p) => p.text));
  if (!mined.length) return null;
  return h("section", { class: "card stack", style: "margin-top:16px" }, h("h2", {}, "Questions you ask again and again"),
    h("p", { class: "small muted" }, "Found in your saved chats. Save one as a prompt and the part that changes becomes a blank."),
    h("ul", { class: "pk-mined" }, ...mined.map((m) => h("li", {}, h("div", {}, h("p", {}, m.text), h("p", { class: "small muted" }, `Asked ${m.uses} times in ${plural(m.chats.length, "chat")}`)),
      h("button", { class: "btn small", type: "button", onclick: async () => {
        if (room <= 0) { toast(`Free keeps ${FREE.prompts} prompts. Pro keeps as many as you like.`); location.hash = "#pro"; return; }
        await putPrompt({ text: m.text, category: "From my chats" }); render(); toast("Saved as a prompt.");
      } }, "Save as prompt")))));
}
