// Kalpa Map Story checkout add-on (19 Dec 2026; Akhil picked "Both": the skill download ₹299 / $9 and a made-for-you video
// ₹499 / $15, and "Run everything on Oracle or n8n or GitHub"). Payment, refunds and restore are the existing app checkout
// (_apps/pay-core.mjs, catalog items mapstory-*). This file only adds what happens after a verified payment:
//   POST /map-story/api/file    {unlock, skill}     -> a skill zip, read from Netlify Blobs: skill "map" (unlock "mapstory" or
//                                                     "storypack") or "chart" (unlock "chartstory" or "storypack"; 22 Dec 2026)
//   POST /map-story/api/brief   {topic, lang, ...}  -> saves an unpaid video brief, returns its id
//   POST /map-story/api/claim   {brief, unlock}     -> binds one paid video unlock ("mapstory-video") to one brief, once
//   POST /map-story/api/link    {unlock}            -> the status link again (lost tab or new phone, after /apps/api/restore)
//   GET  /map-story/api/status  ?p=pay_..&k=..      -> where the video is; the script lines once written
//   GET  /map-story/api/video   ?p=..&k=..          -> the finished MP4 (streamed, under Netlify's 20 MB stream limit)
//   POST /map-story/api/revise  {p, k, change}      -> one free change after the first video
// The video itself is made by 08-microapps/map-story/service/worker.py on a GitHub runner (free Groq / Cloudflare models,
// no Claude), which reads and writes the same Blobs store. Nothing here sends email or stores an email, phone or card.
// Store "mapstory" (strong consistency): brief:<id>, order:<pid>, video:<pid>, skill:zip, chart:zip. The worker deletes briefs and
// videos 30 days after delivery (privacy notice).
import { createHmac, randomBytes, timingSafeEqual } from "node:crypto";
import { checkUnlock, unlockKey, limited, PAGE_LIMIT, SUPPORT } from "../_apps/pay-core.mjs";
import { PID, isEnded } from "../_apps/sales.mjs";

export const MAX_BODY = 4000;
export const LANGS = { en: "English", te: "Telugu", hi: "Hindi" };
export const ASPECTS = { "9:16": "Reel / Short (9:16)", "16:9": "YouTube (16:9)" };
export const BRIEF_ID = /^[a-f0-9]{24}$/;
const TOKEN = /^[a-f0-9]{32}$/;
export const MAX_URL = 2000;   // a status or video link is ~120 characters; anything far longer is not ours
export const BIG = Object.freeze({ tooBig: true });   // readJson's answer for a body over MAX_BODY (413, not 400)
const tooBig = () => json(413, { error: "That is too long. Please shorten it and try again." });
const own = (o, k) => Object.hasOwn(o, k);   // allow-lists: "constructor" or "__proto__" are not a language or a shape
const str = (v) => v === undefined || v === null || typeof v === "string";   // text fields must be text, not objects or arrays
const MIN_FILL_MS = 3000;   // a form sent faster than a person can type is a bot (engineering row 123)

export async function msStore() {
  try { const { getStore } = await import("@netlify/blobs"); return getStore({ name: "mapstory", consistency: "strong" }); }
  catch { return null; }
}

export const json = (status, obj, extra = {}) => new Response(JSON.stringify(obj), {
  status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", "x-content-type-options": "nosniff", ...extra } });

// One clean line: NFC, no control characters or angle brackets, single spaces, capped. Briefs are read by a model and shown
// back as text only, never as HTML.
export const clean = (v, n) => String(v ?? "").normalize("NFC").replace(/[\u0000-\u0008\u000b-\u001f\u007f<>]/g, " ")
  .replace(/[ \t]+/g, " ").replace(/\n{3,}/g, "\n\n").trim().slice(0, n);

const same = (a, b) => { const x = Buffer.from(String(a)), y = Buffer.from(String(b)); return x.length === y.length && timingSafeEqual(x, y); };

export async function readJson(req) {
  if (!(req.headers.get("content-type") || "").includes("application/json")) return null;
  if (Number(req.headers.get("content-length") || 0) > MAX_BODY) return BIG;
  const t = await req.text();
  if (t.length > MAX_BODY) return BIG;
  try { const v = JSON.parse(t); return v && typeof v === "object" && !Array.isArray(v) ? v : null; } catch { return null; }
}

// The status link's key: only the server (and the worker, which shows nothing) can make it.
export function statusKey(pid, env = process.env) {
  const k = unlockKey(env);
  return k ? createHmac("sha256", k).update(`mapstory-status-v1|${pid}`).digest("hex").slice(0, 32) : null;
}

export const statusUrl = (pid, env) => `/map-story/order/?p=${encodeURIComponent(pid)}&k=${statusKey(pid, env)}`;

// Ask the app checkout whether this unlock is real, unrefunded and for the right thing (same checks as /apps/api/unlock).
// null when it is; otherwise the answer to send: 402 with `words`, or "try again" when the check itself could not be made,
// so a paid buyer never hears "no payment found" because the checkout was busy.
export async function unlockRefusal(unlock, want, words, { env, store, ip, fetchImpl }) {
  if (!unlock || typeof unlock !== "object") return json(402, { error: words });
  const r = await checkUnlock(new Request("https://local/apps/api/unlock", { method: "POST", headers: { "content-type": "application/json" },
    body: JSON.stringify({ unlock }) }), { env, store, ip, fetchImpl });
  if (r.status === 429 || r.status >= 500) return json(r.status, { error: "We can't check payments just now. Your payment is safe; please try again in a minute." });
  const j = await r.json().catch(() => ({}));
  return j.ok === true && want.includes(j.item) ? null : json(402, { error: words });
}

// {v, etag} of a stored record, v null when there is none. A storage fault is written to the log and thrown: a paid buyer must
// hear "try again in a minute", never "no order found" (the handlers below answer it with 503).
async function getJson(store, key) {
  if (!store) throw new Error("no store");
  try { const r = await store.getWithMetadata(key, { type: "json" }); return { v: (r && r.data) || null, etag: r && r.etag }; }
  catch (e) { console.error(JSON.stringify({ at: "map-story", event: "storage_down", kind: key.split(":")[0], error: String(e && e.name) })); throw e; }
}
// An order as the buyer may see it: money that went back (a refund, a lost dispute) closes it, whatever the worker wrote.
async function openOrder(store, pid, salesStore) {
  const r = await getJson(store, `order:${pid}`);
  return r.v && await isEnded(pid, salesStore) ? { ...r, v: { ...r.v, state: "refunded" } } : r;
}
const storageDown = () => json(503, { error: "We can't open our order book just now. Your payment and your order are safe; please try again in a minute." });

export function checkBrief(b) {
  const errs = [];
  if (![b.topic, b.facts, b.places, b.lang, b.aspect, b.style].every(str)) errs.push("Please fill the form as text and send it again.");
  const brief = {
    topic: clean(b.topic, 200), lang: String(b.lang || "en"), aspect: String(b.aspect || "9:16"),
    facts: clean(b.facts, 1200), places: clean(b.places, 300), style: b.style === "night" ? "night" : "atlas",
  };
  if (brief.topic.length < 5) errs.push("Please say what the video is about (at least a few words).");
  if (!own(LANGS, brief.lang)) errs.push("Pick English, Telugu or Hindi.");
  if (!own(ASPECTS, brief.aspect)) errs.push("Pick a reel (9:16) or YouTube (16:9).");
  if (b.agree !== "yes") errs.push("Please tick that the brief has no one's private details and you may use these facts.");
  return { brief, errs };
}

// POST /map-story/api/brief
export async function saveBrief(req, { store, ip, now = Date.now() } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, now, "ms-brief", 10)) return json(429, { error: "Too many tries. Please wait a minute." });
  const b = await readJson(req);
  if (b === BIG) return tooBig();
  if (!b) return json(400, { error: "That form did not come through. Please try again." });
  // Hidden bot trap filled: say so. It used to answer "ok" with an id that was never saved, so a buyer whose autofill tool filled
  // the trap could pay for a brief we did not have (24 Dec 2026, FORM-CHECKS 5).
  if (b.website) return json(400, { error: "That did not go through. Please press the button once more." });
  if (!(Number(b.elapsed) >= MIN_FILL_MS)) return json(400, { error: "Please take a moment to fill the form, then send it." });
  const { brief, errs } = checkBrief(b);
  if (errs.length) return json(400, { error: errs.join(" "), errors: errs });
  if (!store) return json(503, { error: `Orders are not open yet. Please write to ${SUPPORT}.` });
  const id = randomBytes(12).toString("hex");
  try { await store.setJSON(`brief:${id}`, { brief, state: "unpaid", at: now }); }
  catch { return json(503, { error: "We could not save your brief just now. Please try again." }); }
  return json(200, { ok: true, id });
}

// POST /map-story/api/claim: one paid video for one brief. Safe to repeat (a reload after paying gives the same answer).
export async function claimBrief(req, { env = process.env, store, ip, fetchImpl = fetch, now = Date.now(), salesStore = null } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, now, "ms-claim", 20)) return json(429, { error: "Too many tries. Please wait a minute." });
  const b = await readJson(req);
  if (b === BIG) return tooBig();
  if (!b || !BRIEF_ID.test(String(b.brief || ""))) return json(400, { error: "Your brief was not found on this phone. Please fill it again." });
  if (!store || !statusKey("x", env)) return json(503, { error: `Orders are not open yet. Please write to ${SUPPORT}.` });
  const no = await unlockRefusal(b.unlock, ["mapstory-video"], "We could not find a paid video order on this phone. Use 'Paid already?' with your payment ID.", { env, store: salesStore, ip, fetchImpl });
  if (no) return no;
  const pid = b.unlock.pid;
  let have, br;
  try { have = (await getJson(store, `order:${pid}`)).v; br = have ? null : (await getJson(store, `brief:${b.brief}`)).v; } catch { return storageDown(); }
  const answer = (o) => (o.brief_id === b.brief ? json(200, { ok: true, status: statusUrl(pid, env) })
    : json(409, { error: "This payment already has a video brief. For a second video, please order again.", status: statusUrl(pid, env) }));
  if (have) return answer(have);
  if (!br || br.state !== "unpaid") return json(404, { error: "That brief has expired or was already used. Please fill it again." });
  const order = { brief_id: b.brief, brief: br.brief, state: "queued", at: now, revisions: 0, item: b.unlock.item };
  try {
    const r = await store.setJSON(`order:${pid}`, order, { onlyIfNew: true });
    if (r && r.modified === false) return answer((await getJson(store, `order:${pid}`)).v || {}); // two tabs at once: the other one was first
    await store.setJSON(`brief:${b.brief}`, { ...br, state: "paid", pid });
  } catch { return json(503, { error: "We could not save your order just now. Please try again in a minute; your payment is safe." }); }
  return json(200, { ok: true, status: statusUrl(pid, env) });
}

// POST /map-story/api/link {unlock}: the status link again, for a buyer who restored their payment on a new phone.
export async function linkAgain(req, { env = process.env, store, ip, fetchImpl = fetch, now = Date.now(), salesStore = null } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, now, "ms-link", 20)) return json(429, { error: "Too many tries. Please wait a minute." });
  const b = await readJson(req);
  if (b === BIG) return tooBig();
  const no = await unlockRefusal(b && b.unlock, ["mapstory-video"], "We could not find a paid video order for that payment.", { env, store: salesStore, ip, fetchImpl });
  if (no) return no;
  let have;
  try { have = (await getJson(store, `order:${b.unlock.pid}`)).v; } catch { return storageDown(); }
  return have ? json(200, { ok: true, status: statusUrl(b.unlock.pid, env) }) : json(200, { ok: true, status: null });
}

function authed(url, env) {
  if (url.href.length > MAX_URL) return null;
  const p = url.searchParams.get("p") || "", k = url.searchParams.get("k") || "";
  const want = PID.test(p) ? statusKey(p, env) : null;
  return want && TOKEN.test(k) && same(want, k) ? p : null;
}

const WORDS = {
  queued: "Your order is in the queue. Work starts within a few minutes.",
  drafting: "Writing your script and checking the facts.",
  rendering: "Drawing your video.",
  ready: "Your video is ready.",
  revise: "Making your change.",
  needs_help: `Something went wrong on our side. We will finish it by hand or refund you; you can also write to ${SUPPORT}.`,
  refunded: "The money for this order went back to you, so the order is closed.",
  expired: "This video was deleted 30 days after delivery, as promised. Write to us if you need it again.",
};

const PROMISE_MS = 24 * 3600 * 1000; // the sales page: "at most 24 hours", and a late order says so here
const LATE = `Your video is late: we promised it within 24 hours. We are still working on it. You can wait, or write to ${SUPPORT} for a full refund.`;
// A delivered video stays downloadable while its change is being made, and when that change could not be made.
const canDownload = (o) => !!o.video_key && o.state !== "expired" && o.state !== "refunded";

const isLate = (o, now) => ["queued", "drafting", "rendering"].includes(o.state) && !o.ready_at && now - o.at > PROMISE_MS;
const lines = (list, most, chars) => (Array.isArray(list) ? list.slice(0, most).map((s) => clean(s, chars)) : []);

// GET /map-story/api/status
export async function orderStatus(req, { env = process.env, store, ip, now = Date.now(), salesStore = null } = {}) {
  if (limited(ip, now, "ms-status", PAGE_LIMIT)) return json(429, { error: "Too many checks. Please wait a minute." });
  const pid = authed(new URL(req.url), env);
  if (!pid) return json(404, { error: "That order link is not complete. Use 'Paid already?' with your payment ID." });
  let o;
  try { o = (await openOrder(store, pid, salesStore)).v; } catch { return storageDown(); }
  if (!o) return json(404, { error: "No order found for this link." });
  const brief = o.brief || {}; // an expired order keeps no brief
  const late = isLate(o, now);
  return json(200, {
    state: o.state, words: late ? LATE : WORDS[o.state] || WORDS.queued, late, at: o.at, ready_at: o.ready_at || null,
    lang: brief.lang || null, aspect: brief.aspect || null, topic: brief.topic || null,
    script: lines(o.script, 40, 240), sources: lines(o.sources, 8, 200),
    changes_left: o.state === "ready" ? Math.max(0, 1 - (o.revisions || 0)) : 0,
    video: canDownload(o), expires_at: o.expires_at || null,
  });
}

// GET /map-story/api/video
export async function videoFile(req, { env = process.env, store, ip, now = Date.now(), salesStore = null } = {}) {
  if (limited(ip, now, "ms-video", 30)) return new Response("Too many downloads. Please wait a minute.", { status: 429 });
  const pid = authed(new URL(req.url), env);
  if (!pid || !store) return new Response("Not found", { status: 404 });
  let o;
  try { o = (await openOrder(store, pid, salesStore)).v; } catch { return new Response("Please try again in a minute", { status: 503 }); }
  if (!o || !canDownload(o)) return new Response("Not ready yet", { status: 404 });
  let blob = null;
  try { blob = await store.get(o.video_key, { type: "stream" }); } catch { blob = null; }
  if (!blob) return new Response("Not found", { status: 404 });
  return new Response(blob, { status: 200, headers: { "content-type": "video/mp4", "cache-control": "private, no-store",
    "content-disposition": `attachment; filename="map-story-${pid.slice(-6)}.mp4"`, "x-content-type-options": "nosniff" } });
}

// POST /map-story/api/revise
export async function askChange(req, { env = process.env, store, ip, now = Date.now(), salesStore = null } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, now, "ms-revise", 10)) return json(429, { error: "Too many tries. Please wait a minute." });
  const b = await readJson(req);
  if (b === BIG) return tooBig();
  if (!b) return json(400, { error: "That did not come through. Please try again." });
  if (![b.p, b.k, b.change].every(str)) return json(400, { error: "That did not come through. Please try again." });
  const url = new URL(`https://local/?p=${encodeURIComponent(String(b.p || ""))}&k=${encodeURIComponent(String(b.k || ""))}`);
  const pid = authed(url, env);
  if (!pid) return json(404, { error: "That order link is not complete." });
  const change = clean(b.change, 600);
  if (change.length < 5) return json(400, { error: "Please say what to change." });
  let o, etag;
  try { ({ v: o, etag } = await openOrder(store, pid, salesStore)); } catch { return storageDown(); }
  if (!o) return json(404, { error: "No order found for this link." });
  if ((o.revisions || 0) >= 1) return json(409, { error: `Your free change is used. For more changes, write to ${SUPPORT}.` });
  if (o.state !== "ready") return json(409, { error: WORDS[o.state] || WORDS.queued });
  try { // only if nobody else changed the order since we read it: two phones can't both use the one free change
    const r = await store.setJSON(`order:${pid}`, { ...o, state: "revise", change, attempts: 0, revisions: (o.revisions || 0) + 1, change_at: now }, etag ? { onlyIfMatch: etag } : {});
    if (r && r.modified === false) return json(409, { error: "This order was changed just now on another phone. Please reload the page." });
  } catch { return json(503, { error: "We could not save that just now. Please try again." }); }
  return json(200, { ok: true });
}

// POST /map-story/api/file {unlock, skill}: a skill zip for a paid, unrefunded unlock. skill "map" (default) or "chart".
// "storypack" (both skills, 22 Dec 2026) unlocks either; "mapstory-pro" (Studio Pro lifetime, 23 Dec 2026) adds the map skill. The worker uploads each zip to Blobs (skill:zip, chart:zip) from
// the repo, so the file a buyer gets is always the tested one.
export const SKILLS = {
  map: { key: "skill:zip", unlocks: ["mapstory", "storypack", "mapstory-pro"], file: /^map-story-v[0-9.]+\.zip$/, fallback: "map-story.zip", name: "Map Story" },
  chart: { key: "chart:zip", unlocks: ["chartstory", "storypack"], file: /^chart-story-v[0-9.]+\.zip$/, fallback: "chart-story.zip", name: "Chart Story" },
};

export async function skillFile(req, { env = process.env, store, ip, fetchImpl = fetch, now = Date.now(), salesStore = null } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, now, "ms-file", 20)) return json(429, { error: "Too many downloads. Please wait a minute." });
  const b = await readJson(req);
  if (b === BIG) return tooBig();
  const which = b && Object.hasOwn(b, "skill") ? b.skill : "map";
  const sk = typeof which === "string" && Object.hasOwn(SKILLS, which) ? SKILLS[which] : null;
  if (!sk) return json(400, { error: "Choose which skill to download." });
  const no = await unlockRefusal(b && b.unlock, sk.unlocks, `We could not find a paid ${sk.name} skill on this phone. Use 'Paid already?' with your payment ID.`, { env, store: salesStore, ip, fetchImpl });
  if (no) return no;
  let zip = null, meta = null;
  try { const r = store && await store.getWithMetadata(sk.key, { type: "arrayBuffer" }); zip = r && r.data; meta = r && r.metadata; } catch { zip = null; }
  if (!zip) return json(503, { error: `The download is being prepared. Please try again in an hour or write to ${SUPPORT}.` });
  const name = meta && sk.file.test(String(meta.name)) ? meta.name : sk.fallback;
  return new Response(zip, { status: 200, headers: { "content-type": "application/zip", "cache-control": "private, no-store",
    "content-disposition": `attachment; filename="${name}"`, "x-content-type-options": "nosniff" } });
}

// GET /map-story/api/load -> {open, at}: how many paid video orders are waiting or being made (2 Jan 2027). The company's
// agents and the brain read it to size the free model allowance they keep back for customer orders (00-hq/agents/quota_share.py).
// Private: the count is our sales volume, so it answers only with the key from the site setting MS_LOAD_KEY in the x-kalpa-key
// header (the same value is a GitHub secret for the agents and an env line for the brain), and 404 to anyone else. Only a
// count: no order, brief or payment ID. Every order is read (Netlify's list fetches all pages); cached a minute.
const OPEN = new Set(["queued", "drafting", "rendering", "revise"]);
let loadCache = null;
// In: the request (x-kalpa-key header) and {store, ip, env, now}. Out: 200 {open, at}, 404, 429 or 503.
export async function openLoad(req, { store, ip, env = process.env, now = Date.now() } = {}) {
  if (limited(ip, now, "ms-load", 30)) return json(429, { error: "Too many checks. Please wait a minute." });
  const key = String(env.MS_LOAD_KEY || "");
  if (key.length < 16 || !same(req.headers.get("x-kalpa-key") || "", key)) return json(404, { error: "Not found." });
  const priv = { "cache-control": "private, no-store" };
  if (loadCache && now - loadCache.at < 60_000) return json(200, loadCache, priv);
  let open = 0;
  try {
    const { blobs } = await store.list({ prefix: "order:" });
    for (const b of blobs || []) { const o = (await getJson(store, b.key)).v; if (o && OPEN.has(o.state)) open += 1; }
  } catch { return json(503, { error: "The order book can't be read just now." }); }
  loadCache = { open, at: now };
  return json(200, loadCache, priv);
}
// For tests: forget the cached count.
export const _resetLoad = () => { loadCache = null; };
