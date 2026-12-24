// "Sync from your account (optional)": a separate card under the export-file path. Each site where sync is offered has
// a switch the person turns on themselves, after a short notice they accept; its status; when it was turned on and last
// synced. A sync runs only in that site's own open tab, with their own session, and only when they press "Sync now"
// (with "Open [site]" when no tab is open), showing n of N with Pause and Cancel. Sites where sync isn't offered say so
// and point to the export file. Opening this card sends nothing anywhere: the short policy list is checked only when the
// person turns a site on or presses Sync now. The run itself is lib/sync/content-host.ts.
import "../../../assets/sync-acct.css";
import { SITE_IDS, SITE_NAMES, type SiteId } from "../../../lib/model";
import { netFetch } from "../../../lib/net";
import { SITES } from "../../../lib/sites";
import { connectorFor } from "../../../lib/sync/index";
import type { Progress } from "../../../lib/sync/run";
import { accepted, readStore, STATUS_WORDS, statusOf, type SyncStore, turnOff, turnOn } from "../../../lib/sync/store";
import { type PolicyCache, policyFrom, refreshPolicy, siteAllowed, type SyncPolicy } from "../../../lib/sync-policy";
import { chats, reload } from "../state";
import { day, h, plural, siteBadge, toast } from "../ui";
import { ACTIVE, COMPANY, PROBLEM, progressWords, startWords, unavailableWords } from "./import-account-words";
import { askNotice } from "./import-notice";

type Live = Progress & { site: SiteId };
const live = new Map<SiteId, Live>();
let policy: SyncPolicy = policyFrom(undefined);
let listening = false;
let redrawCurrent: (() => void) | null = null;

const hostsOf = (site: SiteId) => SITES.find((x) => x.id === site)?.hosts ?? [];
const tabsFor = (site: SiteId) => browser.tabs.query({ url: hostsOf(site).map((x) => `https://${x}/*`) });
const homeOf = (site: SiteId) => `https://${hostsOf(site)[0] ?? ""}/`;
const active = (p?: Live) => !!p && ACTIVE.has(p.phase);
const loadCache = async () => (await browser.storage.local.get("sync.policy"))["sync.policy"] as PolicyCache | undefined;

/** The policy list from our website (at most every 12 hours; the trust log shows each fetch). Fails closed. */
async function checkPolicy(): Promise<SyncPolicy> {
  const r = await refreshPolicy({
    now: () => Date.now(),
    get: async (url) => {
      const res = await netFetch(url, { purpose: "Account sync: check which AI sites it may run on (a short list; nothing about you or your chats is sent)", credentials: "omit", cache: "no-store", redirect: "error", signal: AbortSignal.timeout(10_000) });
      return { ok: res.ok, status: res.status, size: Number(res.headers.get("content-length")) || null, text: () => res.text() };
    },
    load: loadCache,
    save: (c) => browser.storage.local.set({ "sync.policy": c }),
  });
  policy = r.policy;
  return policy;
}

/** Tells the site's own tab to start, pause, resume or stop. */
async function toTab(site: SiteId, msg: Record<string, unknown>): Promise<{ ok: boolean; answer?: unknown; noTab?: boolean }> {
  const [tab] = await tabsFor(site);
  if (tab?.id === undefined) return { ok: false, noTab: true };
  try { return { ok: true, answer: await browser.tabs.sendMessage(tab.id, msg) }; }
  catch { return { ok: false }; }   // the tab was open before the extension was installed or updated: it needs a reload
}

/** This site's chats already in the vault with their words (from an export file or a saved page), so sync skips them
 *  unless they changed on the site since. */
const knownFor = (site: SiteId) => Object.fromEntries(chats.filter((c) => c.site === site && c.messages.length).map((c) => [c.siteChatId, c.updatedAt]));

function progressLine(site: SiteId, p?: Live): HTMLElement {
  const bar = h("progress", { class: "as-bar", max: Math.max(1, p?.total ?? 1), value: p?.done ?? 0, "aria-label": `${SITE_NAMES[site]} sync progress` });
  if (!p || p.phase === "listing" || p.phase === "waiting") bar.removeAttribute("value");   // indeterminate
  return h("div", { class: `as-prog${active(p) ? " on" : ""}`, role: "status" },
    active(p) ? bar : null,
    h("p", { class: `small ${p && PROBLEM.has(p.phase) ? "as-problem" : "muted"}` }, p ? progressWords(SITE_NAMES[site], p) : ""));
}

async function syncNow(site: SiteId, note: HTMLElement, redraw: () => void) {
  const name = SITE_NAMES[site];
  note.replaceChildren();
  if (!siteAllowed(await checkPolicy(), site)) { redraw(); return; }
  const r = await toTab(site, { type: "sync:start", site, known: knownFor(site) });
  const a = r.answer as { started?: boolean; why?: string } | null | undefined;
  if (r.noTab) {
    note.replaceChildren(h("span", {}, `Open ${name} in a tab and sign in, then press Sync now.`), " ",
      h("a", { class: "btn small as-open", href: homeOf(site), target: "_blank", rel: "noopener noreferrer" }, `Open ${name}`));
    return;
  }
  if (!r.ok || !a) { note.textContent = `Reload your ${name} tab, then press Sync now.`; return; }
  if (!a.started) { note.textContent = startWords(name, a.why); return; }
  live.set(site, { site, phase: "listing", done: 0, total: 0, saved: 0, found: 0 });
  redraw();
}

function siteRow(site: SiteId, st: SyncStore, redraw: () => void): HTMLElement {
  const name = SITE_NAMES[site], c = connectorFor(site), allowed = siteAllowed(policy, site) && !!c;
  const on = allowed && (st["sync.on"] ?? []).includes(site), run = st["sync.runs"]?.[site], p = live.get(site), acc = accepted(st, site);
  const status = statusOf(allowed, !!c?.verified, run);
  const note = h("p", { class: "small muted as-note", "aria-live": "polite" });
  const sw = h("input", { type: "checkbox", role: "switch", class: "as-sw", checked: on, id: `as-sw-${site}`, "aria-describedby": `as-st-${site}` }) as HTMLInputElement;
  sw.addEventListener("change", async () => {
    sw.disabled = true;
    try {
      if (sw.checked) {
        if (!acc && !(await askNotice(name, COMPANY[site]))) { sw.checked = false; return; }
        const pol = await checkPolicy();
        if (!(await turnOn(site, !acc, pol, Date.now()))) { sw.checked = false; toast(startWords(name, "off-by-us")); return; }
        toast(`Sync is on for ${name}. Open ${name} in a tab, then press Sync now.`);
      } else {
        if (active(live.get(site))) await toTab(site, { type: "sync:cancel" });
        await turnOff(site);
        toast(`Sync is off for ${name}. Chats already saved stay in your vault.`);
      }
    } finally { redraw(); }
  });
  const meta = [acc && on ? `On since ${day(acc.at)}` : "", run?.lastAt ? `last sync ${day(run.lastAt)}` : on ? "not synced yet" : "", run?.count ? plural(run.count, "chat") : ""].filter(Boolean).join(" · ");
  const btn = (label: string, cls: string, fn: () => void) => h("button", { class: `btn ${cls}`, type: "button", onclick: fn }, label);
  const actions = !on ? null : h("div", { class: "row as-acts" }, ...(active(p)
    ? [p?.phase === "paused" ? btn("Resume", "primary", () => void toTab(site, { type: "sync:resume" })) : btn("Pause", "", () => void toTab(site, { type: "sync:pause" })),
      btn("Cancel", "danger", () => void toTab(site, { type: "sync:cancel" }))]
    : [h("button", { class: "btn primary", type: "button", "data-sync": site, onclick: async (e: Event) => {
        const b = e.currentTarget as HTMLButtonElement; b.disabled = true; b.setAttribute("aria-busy", "true");
        try { await syncNow(site, note, redraw); } catch { note.textContent = "Couldn't start the sync. Your vault is safe; try again."; }
        finally { b.disabled = false; b.removeAttribute("aria-busy"); }
      } }, "Sync now")]));
  return h("li", { class: `as-row${on ? " is-on" : ""}`, "data-site": site },
    h("div", { class: "as-head" }, siteBadge(site),
      h("span", { class: `as-pill s-${status}`, id: `as-st-${site}` }, STATUS_WORDS[status]),
      allowed ? h("label", { class: "as-swl", for: `as-sw-${site}` }, h("span", { class: "sr" }, `Sync from ${name}`), sw, h("span", { class: "as-track", "aria-hidden": "true" })) : null),
    !allowed ? h("p", { class: "small as-off" }, unavailableWords(name, "now"), policy.sites[site]?.note ? ` ${policy.sites[site]?.note}` : "") : null,
    allowed && !c?.verified ? h("p", { class: "small muted" }, `Unverified: not yet confirmed against a recent source, so it may not work. The export file always does.`) : null,
    meta ? h("p", { class: "small muted as-meta" }, meta) : null,
    actions, on ? progressLine(site, p) : null, note);
}

function laterList(): HTMLElement | null {
  const off = SITE_IDS.filter((s) => policy.sites[s]?.availability !== "now");
  if (!off.length) return null;
  return h("div", { class: "as-later" }, h("h3", {}, "Other AI sites"),
    h("ul", { class: "as-later-list" }, ...off.map((s) => h("li", { "data-site": s }, siteBadge(s), h("span", { class: "small muted" }, unavailableWords(SITE_NAMES[s], policy.sites[s]!.availability))))));
}

/** Asks each open tab of a turned-on site whether a sync is running there (the vault may have been reopened). */
async function catchUp(st: SyncStore) {
  for (const s of st["sync.on"] ?? []) {
    if (live.has(s)) continue;
    const r = await toTab(s, { type: "sync:status" }).catch(() => null);
    const a = r?.answer as Live | null | undefined;
    if (a && a.site === s && ACTIVE.has(a.phase)) { live.set(s, a); redrawCurrent?.(); }
  }
}

/** The card, drawn at once with placeholder rows, then filled from what is stored on this device (no network). */
export function accountCard(): HTMLElement {
  const now = SITE_IDS.filter((s) => policy.sites[s]?.availability === "now");
  const list = h("ul", { class: "as-list", "aria-busy": "true" }, ...now.map(() => h("li", { class: "as-row as-skel", "aria-hidden": "true" }, h("span", { class: "sk sk-a" }), h("span", { class: "sk sk-b" }))));
  const later = h("div", {});
  const card = h("section", { class: "card stack as-card", id: "accountSync", "aria-labelledby": "asTitle" },
    h("h2", { id: "asTitle" }, "Sync from your account (optional)"),
    h("p", { class: "small" }, "The export file above is the recommended way. If you prefer, this browser can read your own chats from a site where you're signed in, each time you press Sync now. You turn it on per site, the chats stay on this device, and nothing is sent to us."),
    list, later);
  const draw = async () => {
    try {
      const st = await readStore();
      policy = policyFrom(st["sync.policy"]);
      list.replaceChildren(...SITE_IDS.filter((s) => policy.sites[s]?.availability === "now").map((s) => siteRow(s, st, () => void draw())));
      later.replaceChildren(laterList() ?? "");
      return st;
    } catch {
      list.replaceChildren(h("li", { class: "as-problem small" }, "Account sync couldn't load. Your vault is safe, and the export file works as always."));
      return null;
    } finally { list.removeAttribute("aria-busy"); }
  };
  redrawCurrent = () => { if (card.isConnected) void draw(); };
  void draw().then((st) => { if (st) void catchUp(st); });
  if (!listening) {
    listening = true;
    browser.runtime.onMessage.addListener((m: Live & { type?: string }) => {
      if (m?.type !== "sync:progress" || !SITE_IDS.includes(m.site)) return false;
      const was = live.get(m.site);
      live.set(m.site, m);
      const el = document.querySelector(`#accountSync .as-row[data-site="${m.site}"]`);
      // same buttons: only the progress line changes (nothing jumps); start or end of a run: the row redraws
      if (el && active(was) === active(m) && (was?.phase === "paused") === (m.phase === "paused")) el.querySelector(".as-prog")?.replaceWith(progressLine(m.site, m));
      else redrawCurrent?.();
      if (!active(m)) {
        void reload().catch(() => {});
        if (m.phase === "done" || m.phase === "partial") toast(`${SITE_NAMES[m.site]}: ${m.total ? `${plural(m.saved, "chat")} saved or updated` : "already up to date"}.`);
      }
      return false;
    });
  }
  return card;
}
