// v2.8 popup extras: the newest restore point next to Save & close ("close tabs without fear", CHI 2021), and the
// Someday card (one old saved tab a day, Tabs.do UIST 2021). Loaded by main.ts; talks only to our own background.
import { relTime } from "../../lib/session-ui";
import { localDay } from "../../lib/someday";

const send = <T = Record<string, unknown>>(msg: object) =>
  (browser.runtime.sendMessage(msg) as Promise<T & { ok: boolean; error?: string }>).catch(() => ({ ok: false, error: "Tab Lifeboat is busy. Try again." }) as T & { ok: boolean; error?: string });
const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const today = () => localDay();

interface Last { at: number; id: string; why: string; state: string; tabs: number }
async function showPoint() {
  const r = await send<{ points: { id: string; createdAt: number }[]; last: Last | null; check: { damaged: string[] } | null }>({ type: "points-status" });
  if (!r.ok || !r.points?.length) return;
  const p = r.points[0]!;   // newest first (listSessions order)
  const bad = r.check?.damaged.includes(p.id) || (r.last?.id === p.id && r.last.state === "damaged");
  $("point-when").textContent = relTime(p.createdAt);
  const st = $("point-state"); st.textContent = bad ? "Needs a look" : "Checked"; st.classList.toggle("bad", !!bad);
  const b = $<HTMLButtonElement>("point-restore");
  b.onclick = async () => { b.disabled = true; const x = await send({ type: "restore", id: p.id }); b.disabled = false; if (!x.ok) st.textContent = x.error || "Something went wrong."; };
  $("point").hidden = false;
}

interface Item { url: string; title: string; savedAt: number }
async function showSomeday() {
  const { somedayLater } = await browser.storage.local.get("somedayLater").catch(() => ({ somedayLater: null }));
  if (somedayLater === today()) return;
  const r = await send<{ item: Item | null }>({ type: "someday-get" }); if (!r.ok || !r.item) return;
  // one card at a time: the restart banner, a warning or another question always comes first
  if (["banner", "stale", "rate", "checkin", "insights"].some((id) => !$(id).hidden)) return;
  const it = r.item; const box = $("someday");
  $("someday-title").textContent = it.title; $("someday-title").title = it.url; $("someday-when").textContent = relTime(it.savedAt);
  const hide = () => { box.hidden = true; };
  $("someday-open").onclick = () => { void browser.tabs.create({ url: it.url, active: true }).catch(() => {}); hide(); };
  $("someday-done").onclick = async () => { await send({ type: "someday-done", url: it.url }); hide(); };
  $("someday-later").onclick = async () => { await browser.storage.local.set({ somedayLater: today() }).catch(() => {}); hide(); };
  box.hidden = false;
}

void showPoint();
setTimeout(() => void showSomeday(), 500);   // after the status call has drawn the banner and the questions
