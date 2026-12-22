// The side panel: what's on this tab, one-tap save, a quick search and a way into the full vault.
import { BRAND } from "../../lib/brand";
document.title = BRAND.name;
import "@fontsource/anek-latin/400.css";
import "@fontsource/anek-latin/600.css";
import "@fontsource/rozha-one/400.css";
import "../../assets/ui.css";
import { allChats } from "../../lib/db";
import { SITE_NAMES, type SiteId } from "../../lib/model";
import { parseQuery, snippet, VaultIndex } from "../../lib/search";
import { sendToAI, sentWords } from "../../lib/insert";
import { fill, type KitPrompt, listPrompts, markUsed, parseBlanks, validate, type Values } from "../../lib/promptkit";
import { getSettings } from "../../lib/settings";
import { siteFor } from "../../lib/sites";

type Kid = Node | string | null | undefined | false;
function h<K extends keyof HTMLElementTagNameMap>(tag: K, attrs: Record<string, unknown> = {}, ...kids: Kid[]): HTMLElementTagNameMap[K] {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2), v as EventListener);
    else if (k === "class") el.className = String(v);
    else if (k === "style") el.style.cssText = String(v);   // CSSOM, allowed by the strict CSP (a style attribute is not)
    else el.setAttribute(k, v === true ? "" : String(v));
  }
  for (const c of kids) if (c) el.append(c);
  return el;
}
const main = document.getElementById("main") as HTMLElement;
const vault = (hash = "") => browser.tabs.create({ url: browser.runtime.getURL(`/vault.html${hash}`) });

async function currentTab() {
  const [tab] = await browser.tabs.query({ active: true, currentWindow: true });
  // the URL is only visible on the AI sites this extension may read; anywhere else it's undefined, which is the point
  const site = tab?.url ? siteFor(new URL(tab.url).hostname) : null;
  return { tab, site };
}

async function render() {
  const [settings, chats, { tab, site }] = await Promise.all([getSettings(), allChats(), currentTab()]);
  const index = new VaultIndex(chats);
  main.replaceChildren();
  main.append(h("h1", {}, BRAND.name));

  if (!settings.consent) {
    main.append(h("section", { class: "card stack" },
      h("p", {}, "Save your AI chats on this computer and find any answer in a second. Nothing leaves your browser."),
      h("button", { class: "btn primary", type: "button", onclick: () => vault("#welcome") }, "Set up (one minute)")));
    return;
  }

  // this tab
  const status = h("p", { class: "small", role: "status" });
  const saveBtn = h("button", { class: "btn primary", type: "button" }, "Save this chat") as HTMLButtonElement;
  saveBtn.addEventListener("click", async () => {
    if (tab?.id === undefined) return;
    saveBtn.disabled = true; status.textContent = "Reading the whole chat…";
    const r = await browser.tabs.sendMessage(tab.id, { type: "save-here" }).catch(() => null);
    saveBtn.disabled = false;
    status.textContent = r ? "Done. Look at the message on the page." : "Reload the AI page once, then try again (it was open before the extension was installed).";
    void render();
  });
  const openId = site && tab?.url ? site.chatId(new URL(tab.url)) : null;
  const saved = openId ? chats.find((c) => c.site === site?.id && c.siteChatId === openId) : undefined;
  main.append(site
    ? h("section", { class: "card stack" }, h("div", { class: "row" }, h("span", { class: "site", "data-s": site.id }, SITE_NAMES[site.id]),
        h("span", { class: "small muted" }, saved ? `Saved · ${saved.messages.length} messages` : "Not saved yet")), saveBtn, status,
        h("p", { class: "small muted" }, "Shortcut: Alt + Shift + S on the chat page."))
    : h("section", { class: "card stack" }, h("p", { class: "small" }, "Open a chat on ChatGPT, Claude, Gemini, DeepSeek, Grok, Perplexity or Copilot to save it here."),
        h("p", { class: "small muted" }, "Already have an export file from one of them? Import it in the vault.")));

  // quick search
  const q = h("input", { type: "search", placeholder: "Search your chats", "aria-label": "Search your saved chats", autocomplete: "off", enterkeyhint: "search" }) as HTMLInputElement;
  const results = h("ul", { class: "plain stack", "aria-label": "Results" });
  let t = 0;
  const run = () => {
    results.replaceChildren();
    if (!q.value.trim()) return;
    const p = parseQuery(q.value);
    const hits = index.search(p.text, p.filters, 8);
    if (!hits.length) { results.append(h("li", { class: "small muted" }, "No matches. Try fewer words.")); return; }
    for (const hit of hits) results.append(h("li", {}, h("a", { href: "#", class: "hit", onclick: (e: Event) => { e.preventDefault(); void vault(`#chat/${hit.chat.id}/${hit.i}`); } },
      h("strong", {}, hit.chat.title), h("span", { class: "small muted" }, ` · ${SITE_NAMES[hit.chat.site]}`), h("br"),
      h("span", { class: "small" }, snippet(hit.answer || hit.prompt, hit.terms, 120)))));
  };
  q.addEventListener("input", () => { clearTimeout(t); t = window.setTimeout(run, 200); });
  main.append(h("section", { class: "stack" }, h("h2", {}, "Find"), q, results,
    h("p", { class: "small muted" }, `${chats.length.toLocaleString()} chats saved on this computer.`)));
  main.append(await promptsBlock(site?.id ?? null));
  main.append(h("button", { class: "btn", type: "button", onclick: () => vault("#search") }, "Open the full vault"));
  q.focus();
}

browser.tabs.onActivated.addListener(() => void render());
browser.tabs.onUpdated.addListener((_id, info) => { if (info.status === "complete") void render(); });
void render();

// Prompts: fill in the blanks and put the prompt into this AI's message box (never sent for you).
async function promptsBlock(here: SiteId | null) {
  const list = (await listPrompts()).slice(0, 8);
  const box = h("section", { class: "stack" }, h("h2", {}, "Prompts"));
  if (!list.length) { box.append(h("p", { class: "small muted" }, "Save prompts in the vault, then use them here in one tap."), h("button", { class: "btn small", type: "button", onclick: () => vault("#prompts") }, "Add a prompt")); return box; }
  const ul = h("ul", { class: "sp-prompts" });
  for (const p of list) {
    const li = h("li", {}, h("button", { class: "linkish", type: "button", onclick: () => li.replaceChildren(form(p, here, () => li.replaceChildren(...row()))) }, p.title));
    const row = () => [h("button", { class: "linkish", type: "button", onclick: () => li.replaceChildren(form(p, here, () => li.replaceChildren(...row()))) }, p.title)];
    ul.append(li);
  }
  box.append(ul, h("p", { class: "small muted" }, here ? `Goes into the ${SITE_NAMES[here]} box; you press send.` : "Open an AI site to put a prompt straight into its box."));
  return box;
}
function form(p: KitPrompt, here: SiteId | null, close: () => void) {
  const values: Values = {};
  const fields = parseBlanks(p.text).map((b) => {
    const input = (b.options?.length ? h("select", {}, ...b.options.map((o) => h("option", { value: o }, o))) : h("input", { type: "text", value: b.default ?? "" })) as HTMLInputElement;
    if (b.options?.length) values[b.name] = b.options[0]!; else if (b.default) values[b.name] = b.default;
    input.addEventListener("input", () => { values[b.name] = input.value; });
    return h("label", { class: "stack small" }, h("span", {}, b.name), input);
  });
  const msg = h("p", { class: "small", "aria-live": "polite" });
  const use = async (how: "put" | "copy") => {
    const v = validate(p.text, values);
    if (!v.ok) { msg.textContent = `Fill in: ${v.missing.join(", ")}.`; return; }
    const text = fill(p.text, values);
    if (how === "copy" || !here) { await navigator.clipboard.writeText(text); msg.textContent = "Copied."; }
    else { const r = await sendToAI(here, text); msg.textContent = sentWords(here, r); }
    await markUsed(p);
  };
  return h("div", { class: "card stack" }, h("strong", {}, p.title), ...fields,
    h("div", { class: "row" }, here ? h("button", { class: "btn small primary", type: "button", onclick: () => use("put") }, `Put into ${SITE_NAMES[here]}`) : null,
      h("button", { class: "btn small", type: "button", onclick: () => use("copy") }, "Copy"), h("button", { class: "btn small", type: "button", onclick: close }, "Close")), msg);
}
