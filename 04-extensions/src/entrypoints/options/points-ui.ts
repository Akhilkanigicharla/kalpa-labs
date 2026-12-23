// v2.8 "Restore points" card on the settings page: settings, the kept points with their check result, Keep now and
// Check all. The rules are in lib/points.ts; the background side in lib/points-bg.ts.
import { plural, relTime } from "../../lib/session-ui";

type Send = <T = Record<string, unknown>>(msg: object) => Promise<T & { ok: boolean; error?: string }>;
const send: Send = (msg) => (browser.runtime.sendMessage(msg) as Promise<never>).catch(() => ({ ok: false, error: "Tab Lifeboat is busy. Try again." }) as never);
const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const el = (tag: string, text = "", cls = "") => Object.assign(document.createElement(tag), { textContent: text, className: cls });

interface Cfg { start: boolean; daily: string | null; limit: number | null; keep: number }
interface PointRow { id: string; name: string; createdAt: number; why: string; tabs: number; starred: boolean }
interface Check { at: number; total: number; good: number; damaged: string[] }
interface Status { plan: "free" | "pro"; cfg: Cfg; max: number; points: PointRow[]; check: Check | null }

let damaged = new Set<string>();
function say(parts: (string | [string])[]) {   // [text] = bold; each part is its own node, so each is translated on its own
  $("pt-msg").replaceChildren(...parts.flatMap((p, i) => [...(i ? [" "] : []), Array.isArray(p) ? el("b", p[0]) : el("span", p)]));
}
function sayCheck(c: Check | null, total: number) {
  if (!total) { say(["No restore points yet. The first is kept when the browser next starts or when your tabs pass the limit."]); return; }
  if (!c) return;
  if (c.damaged.length) say(["Needs a look:", [plural(c.damaged.length, "restore point")], "The saved copy doesn't match its seal. Keep a new restore point now."]);
  else say(["Checked just now:", [plural(c.total, "restore point")], "Each one will restore."]);
}

function list(rows: PointRow[]) {
  $("pt-list").replaceChildren(...rows.map((r) => {
    const li = el("li"); const name = el("span", r.name, "pt-name"); name.setAttribute("translate", "no");
    const sub = el("span", `${plural(r.tabs, "tab")} · ${relTime(r.createdAt)}`, "hint");
    const bad = damaged.has(r.id) ? [el("span", "Needs a look", "pt-bad")] : [];
    const b = el("button", "Restore") as HTMLButtonElement; b.type = "button";
    b.addEventListener("click", async () => { b.disabled = true; const x = await send({ type: "restore", id: r.id }); b.disabled = false; if (!x.ok) say([x.error || "Something went wrong."]); });
    li.append(name, sub, ...bad, b); return li;
  }));
}

async function load() {
  const r = await send<Status>({ type: "points-status" }); if (!r.ok) { say([r.error || "Something went wrong."]); return; }
  damaged = new Set(r.check?.damaged ?? []);
  $<HTMLInputElement>("pt-start").checked = r.cfg.start;
  $<HTMLInputElement>("pt-limit").value = r.cfg.limit === null ? "" : String(r.cfg.limit);
  const daily = $<HTMLInputElement>("pt-daily"); daily.value = r.cfg.daily ?? ""; daily.disabled = r.plan !== "pro";
  const keep = $<HTMLInputElement>("pt-keep"); keep.max = String(r.max); keep.value = String(r.cfg.keep);
  if (r.plan !== "pro") $("pt-max").textContent = "Daily restore points are part of Pro.";
  list(r.points); sayCheck(r.check, r.points.length);
}

$("pt-save").addEventListener("click", async () => {
  const lim = $<HTMLInputElement>("pt-limit").value.trim(); const daily = $<HTMLInputElement>("pt-daily");
  const cfg = { start: $<HTMLInputElement>("pt-start").checked, limit: lim ? Number(lim) : null, daily: daily.disabled ? null : daily.value || null, keep: Number($<HTMLInputElement>("pt-keep").value) };
  const r = await send({ type: "points-set", text: JSON.stringify(cfg) });
  say([r.ok ? "Settings saved." : r.error === "pro" ? "Daily restore points are part of Pro." : r.error || "Something went wrong."]);
  if (r.ok) await load().then(() => say(["Settings saved."]));
});
$("pt-now").addEventListener("click", async () => {
  const b = $<HTMLButtonElement>("pt-now"); b.disabled = true;
  const r = await send({ type: "points-now" }); b.disabled = false;
  if (!r.ok) { say([r.error || "Something went wrong."]); return; }
  await load(); say(["Kept a new restore point."]);
});
$("pt-check").addEventListener("click", async () => {
  const b = $<HTMLButtonElement>("pt-check"); b.disabled = true;
  const r = await send<Check>({ type: "points-check" }); b.disabled = false;
  if (!r.ok) { say([r.error || "Something went wrong."]); return; }
  await load(); sayCheck(r, r.total);
});
void load();
