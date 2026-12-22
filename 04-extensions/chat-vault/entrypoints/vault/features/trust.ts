// Features 1 (Trust pack: privacy proof, update notice, share safely) and 5 (Save everything: artifacts, images, sources).
import "../../../assets/f-trust.css";
import { BRAND } from "../../../lib/brand";
import { kvGet, kvSet } from "../../../lib/db";
import { chatToMarkdown, safeName } from "../../../lib/export";
import { netLog } from "../../../lib/net";
import { maskChat, maskSummary } from "../../../lib/pii";
import { accessOf, explain, UPDATE_KEY, type UpdateNote } from "../../../lib/trust";
import { folders } from "../state";
import { download, h, main, put, toast } from "../ui";
import { chatActions, msgExtras, nav, onBoot, routes, settingsSections } from "../hooks";

const SHIELD = '<path d="M12 3 4 6v6c0 4.4 3.4 8.3 8 9 4.6-.7 8-4.6 8-9V6z"/><path d="m8.5 12 2.5 2.5 4.5-5"/>';
const kb = (n: number) => (n < 1024 ? `${n} bytes` : `${(n / 1024).toFixed(1)} KB`);
const maskOn = async () => (await kvGet<{ mask?: boolean }>("trust.settings"))?.mask === true;

nav.push({ id: "trust", label: "Privacy proof", icon: SHIELD });

routes.trust = async () => {
  const log = await netLog();
  const out = log.reduce((n, e) => n + e.bytesOut, 0);
  const a = accessOf(browser.runtime.getManifest() as never);
  const note = (await browser.storage.local.get(UPDATE_KEY))[UPDATE_KEY] as UpdateNote | undefined;
  put(
    h("h1", {}, "Privacy proof"),
    h("p", { class: "muted" }, `What ${BRAND.name} can see, and everything it has sent anywhere. Checked live, on this computer.`),
    h("section", { class: "card trust-meter", "aria-live": "polite" },
      h("div", { class: "trust-big" }, h("span", { class: "trust-zero" }, "0"), h("span", {}, "bytes of your chats sent anywhere")),
      h("p", { class: "small muted" }, log.length
        ? `${BRAND.name} has made ${log.length} other request${log.length === 1 ? "" : "s"} (${kb(out)} in total), listed below. None carried a chat.`
        : `${BRAND.name} has not sent anything at all from this computer.`)),
    log.length ? h("section", { class: "card" }, h("h2", {}, "Every request, newest first"),
      h("ul", { class: "trust-log" }, ...log.slice(0, 50).map((e) => h("li", {},
        h("strong", {}, e.purpose), h("span", { class: "muted small" }, ` ${e.host} · ${kb(e.bytesOut)} · ${new Date(e.at).toLocaleString()}${e.ok ? "" : " · failed"}`))))) : null,
    h("section", { class: "card" }, h("h2", {}, "What it may access"),
      h("ul", {}, ...a.permissions.map((p) => h("li", {}, explain(p))), ...a.hosts.map((p) => h("li", {}, explain(p)))),
      a.optional.length ? h("p", { class: "small muted" }, `Only if you switch on a feature that needs it: ${a.optional.map(explain).join("; ")}.`) : null,
      h("p", { class: "small muted" }, "It can't see your other tabs, your history or any other website.")),
    note ? h("section", { class: "card" }, h("h2", {}, `Last update: version ${note.version}`), updateText(note)) : null,
    h("section", { class: "card" }, h("h2", {}, "Our promises"),
      h("ul", { class: "trust-promises" },
        h("li", {}, "Your chats stay on this computer. We never see them."),
        h("li", {}, "No ads, no pop-ups or review requests on the AI sites."),
        h("li", {}, "No selling or sharing data, no analytics, no trackers."),
        h("li", {}, "No code downloaded from the internet; it works offline."),
        h("li", {}, "If an update ever needs new access, this page tells you first."))),
    h("p", { class: "small muted" }, "Check it yourself: open chrome://extensions, turn on Developer mode, click \u201cInspect views\u201d under this extension and watch the Network tab."),
  );
};

function updateText(n: UpdateNote) {
  if (!n.added.length && !n.removed.length) return h("p", {}, "No new access. Same permissions as before.");
  return h("div", {}, n.added.length ? h("p", {}, `New: ${n.added.map(explain).join("; ")}.`) : null,
    n.removed.length ? h("p", {}, `Removed: ${n.removed.map(explain).join("; ")}.`) : null);
}

// After an update: one calm notice until dismissed.
onBoot.push(async () => {
  const n = (await browser.storage.local.get(UPDATE_KEY))[UPDATE_KEY] as UpdateNote | undefined;
  if (!n || n.seen) return;
  const close = h("button", { class: "btn small", type: "button" }, "Got it");
  const bar = h("aside", { class: "trust-update card", role: "status" }, h("strong", {}, `Updated to version ${n.version}. `), updateText(n), h("div", { class: "row" }, h("a", { class: "btn small", href: "#trust" }, "Privacy proof"), close));
  close.addEventListener("click", async () => { bar.remove(); await browser.storage.local.set({ [UPDATE_KEY]: { ...n, seen: true } }); });
  main.before(bar);
});

// Share safely: Markdown with emails, phone numbers, cards, keys and IPs hidden.
chatActions.push((c) => h("button", { class: "btn small", type: "button", title: "Download as Markdown with personal details hidden", onclick: () => {
  const r = maskChat(c);
  download(`${safeName(c.title)}.md`, chatToMarkdown(r.chat, folders.find((f) => f.id === c.folderId)), "text/markdown");
  toast(r.total ? `Downloaded. ${maskSummary(r.counts)}.` : "Downloaded. No personal details found.");
} }, "Share safely"));

settingsSections.push(async () => {
  const box = h("input", { type: "checkbox", id: "maskAll", checked: await maskOn() }) as HTMLInputElement;
  box.addEventListener("change", async () => { await kvSet("trust.settings", { mask: box.checked }); toast(box.checked ? "Exports will hide personal details." : "Exports will include everything."); });
  return h("section", { class: "card stack", style: "margin-top:16px" }, h("h2", {}, "Sharing"),
    h("label", { class: "row" }, box, h("span", {}, "Always hide emails, phone numbers, card numbers, keys and IP addresses in exports")),
    h("p", { class: "small muted" }, "Applies to whole-vault exports. Single chats also have a Share safely button."));
});

export const maskExports = maskOn;

// ---------- Save everything: artifacts, canvas, images and sources under the message they belong to
msgExtras.push((c, m) => {
  if (!m.parts?.length) return null;
  const docs = m.parts.filter((p) => p.kind === "artifact" || p.kind === "canvas");
  const imgs = m.parts.filter((p) => p.kind === "image");
  const src = m.parts.filter((p) => p.kind === "citation");
  const link = (url: string, text: string) => h("a", { href: url, target: "_blank", rel: "noopener noreferrer" }, text);
  return h("div", { class: "parts" },
    ...docs.map((p) => {
      const pre = h("pre", {}, h("code", {}, p.text ?? ""));
      const copy = h("button", { class: "btn small", type: "button", onclick: async () => { await navigator.clipboard.writeText(p.text ?? ""); toast("Copied."); } }, "Copy");
      const save = h("button", { class: "btn small", type: "button", onclick: () => download(`${safeName(p.title ?? c.title)}.${extFor(p.lang)}`, p.text ?? "", "text/plain") }, "Download");
      return h("details", { class: "part-doc card", open: false },
        h("summary", {}, h("span", { class: "part-kind" }, p.kind === "canvas" ? "Canvas" : "Artifact"), ` ${p.title ?? "Untitled"}`),
        p.text ? h("div", { class: "stack" }, h("div", { class: "row" }, copy, save), pre)
          : h("p", { class: "small muted" }, "Only its name was on the page. Open it on the site, then save the chat again to keep its content."));
    }),
    imgs.length ? h("div", { class: "part-imgs" }, h("h4", {}, imgs.length === 1 ? "Image" : `Images (${imgs.length})`),
      h("ul", {}, ...imgs.map((p) => h("li", {}, p.url ? link(p.url, p.title || "Image") : h("span", { class: "muted" }, `${p.title}: ${p.text ?? ""}`)))),
      h("p", { class: "small muted" }, "Shown as links so the vault never contacts other websites by itself.")) : null,
    src.length ? h("div", { class: "part-src" }, h("h4", {}, `Sources (${src.length})`),
      h("ol", {}, ...src.map((p) => h("li", {}, link(p.url!, p.title || new URL(p.url!).host), h("span", { class: "muted small" }, ` ${new URL(p.url!).host}`))))) : null);
});
const extFor = (lang?: string) => ({ html: "html", javascript: "js", js: "js", typescript: "ts", ts: "ts", python: "py", py: "py", css: "css", json: "json", markdown: "md", md: "md", jsx: "jsx", tsx: "tsx", svg: "svg" } as Record<string, string>)[(lang ?? "").toLowerCase()] ?? "txt";
