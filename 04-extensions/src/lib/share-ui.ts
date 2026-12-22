// v2.7: the share panel, used by a saved session, one tab group inside it, and the popup's "Share this tab group".
// It builds the link here (lib/share.ts), shows what was cleaned, and offers WhatsApp, Telegram, email, SMS, X, Copy, QR
// and the system share sheet. Each app button is a plain link the browser opens; nothing is sent by Tab Lifeboat.
// Text only (textContent), never HTML. The QR code is drawn as SVG rectangles from the qrcode-generator module (MIT).
import qrcode from "qrcode-generator";
import { buildShare, QR_MAX, type Share, SHARE_TABS, shareText, type Target, targetsFor, targetUrl } from "./share";

type Send = <T = Record<string, unknown>>(msg: object) => Promise<T & { ok: boolean; error?: string }>;
const el = <K extends keyof HTMLElementTagNameMap>(tag: K, cls?: string, text?: string) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
const btn = (text: string, cls = "") => { const b = el("button", cls, text); b.type = "button"; return b; };
const NAMES: Record<Target, string> = { whatsapp: "WhatsApp", telegram: "Telegram", email: "Email", sms: "Text message", x: "X" };
const n = (x: number) => x.toLocaleString("en-US");
const tabsWord = (x: number) => `${n(x)} tab${x === 1 ? "" : "s"}`;

/** Draws the panel after `anchor` (or inside `into`). Returns the panel so the caller can remove it. */
export async function openSharePanel(share: Share, o: { send: Send; track?: (e: string, p?: Record<string, unknown>) => void; anchor?: HTMLElement; into?: HTMLElement; onClose?: () => void }): Promise<HTMLElement> {
  const panel = el("section", "share-panel"); panel.setAttribute("aria-label", `Share ${share.name || "tabs"}`);
  const head = el("div", "share-head"); const h = el("h3", "", share.name ? `Share “${share.name}”` : "Share these tabs");
  const close = btn("Close", "ghost"); close.setAttribute("aria-label", "Close sharing");
  head.append(h, close);
  const status = el("p", "hint", "Making the link…"); status.setAttribute("role", "status"); status.setAttribute("aria-live", "polite");
  panel.append(head, status);
  if (o.into) o.into.replaceChildren(panel); else o.anchor?.after(panel);
  const done = () => { panel.remove(); o.onClose?.(); };
  close.onclick = done;
  panel.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.stopPropagation(); done(); } });

  const [st, ref] = await Promise.all([o.send<{ plan: "free" | "pro" }>({ type: "status" }), o.send<{ code: string }>({ type: "refer-status" })]);
  const pro = st.ok && st.plan === "pro";
  const built = await buildShare({ ...share, ref: ref.ok ? ref.code : undefined }, pro ? SHARE_TABS.pro : SHARE_TABS.free);
  if (!built.tabs) { status.textContent = "There's nothing here that can be shared. Only web pages can be shared, and sign-in or private pages are left out."; status.classList.add("warn"); return panel; }
  status.textContent = `${tabsWord(built.tabs)}${built.groups > 1 ? ` in ${n(built.groups)} groups` : ""}. Your friend opens them in one tap, no account needed.`;

  // what changed, so nothing is a surprise
  const notes: string[] = [];
  if (built.secrets) notes.push(`Sign-in codes were removed from ${built.secrets === 1 ? "1 address" : `${n(built.secrets)} addresses`}, so your accounts stay yours.`);
  if (built.left.private) notes.push(`${tabsWord(built.left.private)} left out because they look private (password reset, sign-in or home network pages).`);
  if (built.left.other) notes.push(`${tabsWord(built.left.other)} left out: only web pages can be shared.`);
  if (built.cut) notes.push(pro ? `Only the first ${n(SHARE_TABS.pro)} tabs fit in one link.` : `Free shares up to ${n(SHARE_TABS.free)} tabs at a time; ${tabsWord(built.cut)} left out. Pro shares up to ${n(SHARE_TABS.pro)}.`);
  if (!built.titles) notes.push("Page titles were left out to keep the link short. Your friend sees each site's name instead.");
  if (notes.length) { const ul = el("ul", "share-notes"); for (const t of notes) ul.append(el("li", "", t)); panel.append(ul); }

  const text = shareText(share.name, built.tabs, ref.ok ? ref.code : undefined);
  const row = el("div", "share-targets");
  for (const t of targetsFor(built.url.length)) {
    const a = el("a", `share-btn share-${t}`, NAMES[t]); a.href = targetUrl(t, built.url, text, share.name ? `Tabs: ${share.name}` : "Tabs for you");
    a.target = "_blank"; a.rel = "noopener noreferrer"; a.referrerPolicy = "no-referrer";
    a.onclick = () => o.track?.("shared", { to: t, tabs: built.tabs });
    row.append(a);
  }
  const copy = btn("Copy link", "share-btn");
  copy.onclick = async () => {
    try { await navigator.clipboard.writeText(built.url); status.textContent = "Link copied. Paste it in any chat or email."; o.track?.("shared", { to: "copy", tabs: built.tabs }); }
    catch { status.textContent = "Couldn't copy. Select the link below and copy it."; field.hidden = false; field.select(); }
  };
  row.append(copy);
  const qrBtn = btn("QR code", "share-btn"); row.append(qrBtn);
  if (typeof navigator.share === "function") {
    const more = btn("More…", "share-btn");
    more.onclick = async () => { try { await navigator.share({ title: share.name || "Tabs", text, url: built.url }); o.track?.("shared", { to: "system", tabs: built.tabs }); } catch { /* the person closed the sheet */ } };
    row.append(more);
  }
  panel.append(row);
  const field = el("input", "share-link"); field.type = "text"; field.readOnly = true; field.value = built.url; field.setAttribute("aria-label", "Share link"); field.hidden = true;
  const qrBox = el("div", "share-qr"); qrBox.hidden = true;
  qrBtn.setAttribute("aria-expanded", "false");
  qrBtn.onclick = () => {
    const show = qrBox.hidden; qrBox.hidden = !show; qrBtn.setAttribute("aria-expanded", String(show));
    if (!show || qrBox.childElementCount) return;
    if (new TextEncoder().encode(built.url).length > QR_MAX) { qrBox.append(el("p", "hint", `Too many tabs for a phone camera to read in one QR code. Share fewer tabs (about 8), or send the link instead.`)); return; }
    qrBox.append(qrSvg(built.url), el("p", "hint", "Point your phone's camera here to open these tabs on your phone."));
    o.track?.("shared", { to: "qr", tabs: built.tabs });
  };
  panel.append(field, qrBox, el("p", "hint small", "Your tabs travel inside the link. Tab Lifeboat doesn't store them anywhere."));
  (row.firstElementChild as HTMLElement | null)?.focus();
  return panel;
}

/** A QR code as an SVG made of rectangles (dark on light, with the 4-module quiet zone the standard asks for). */
export function qrSvg(text: string): SVGSVGElement {
  const q = qrcode(0, "M"); q.addData(text, "Byte"); q.make();
  const size = q.getModuleCount(), pad = 4, full = size + pad * 2;
  const NS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(NS, "svg"); svg.setAttribute("viewBox", `0 0 ${full} ${full}`); svg.setAttribute("width", "200"); svg.setAttribute("height", "200");
  svg.setAttribute("role", "img"); svg.setAttribute("aria-label", "QR code for the share link"); svg.setAttribute("shape-rendering", "crispEdges");
  const bg = document.createElementNS(NS, "rect"); bg.setAttribute("width", String(full)); bg.setAttribute("height", String(full)); bg.setAttribute("fill", "#fff"); svg.append(bg);
  let d = "";
  for (let r = 0; r < size; r++) for (let c = 0; c < size; c++) if (q.isDark(r, c)) d += `M${c + pad} ${r + pad}h1v1h-1z`;
  const path = document.createElementNS(NS, "path"); path.setAttribute("d", d); path.setAttribute("fill", "#000"); svg.append(path);
  return svg;
}
