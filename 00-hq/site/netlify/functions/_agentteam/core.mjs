// Agent Team Template delivery (24 Dec 2026). Payment, refunds and restore are the existing app checkout (_apps/pay-core.mjs,
// catalog items agentteam-*, Razorpay in India and PayPal abroad). This file only adds what happens after a verified payment:
//   POST /agent-team/api/link  {unlock}   -> {url, expires}: a download link that works for 10 minutes, signed by the server
//   GET  /agent-team/api/file  ?t=<token> -> the template zip, read from Netlify Blobs (store "agentteam", key "zip:v1")
// The link holds no payment ID or personal data: only its end time, a random nonce and an HMAC made with the unlock key, so it
// can be opened on another device (buy on a phone, download on a laptop) and stops working after 10 minutes.
// The zip is uploaded by 08-microapps/agent-team/tools/upload_zip.mjs from the private pack (never from this public repo).
import { createHmac, randomBytes, timingSafeEqual } from "node:crypto";
import { limited, unlockKey, SUPPORT } from "../_apps/pay-core.mjs";
import { readJson, BIG, json, unlockOk } from "../_mapstory/core.mjs";

export const UNLOCKS = ["agentteam", "agentteam-setup"];   // the template alone, or with the 20-minute setup call
export const LINK_MS = 10 * 60_000;
export const ZIP_KEY = "zip:v1";
export const ZIP_NAME = /^agent-team-template-v\d{1,3}\.\d{1,3}\.\d{1,3}\.zip$/;
const TOKEN = /^(\d{13})\.([a-f0-9]{32})\.([a-f0-9]{64})$/;
const FALLBACK = "agent-team-template.zip";

export async function atStore() {
  try { const { getStore } = await import("@netlify/blobs"); return getStore({ name: "agentteam", consistency: "strong" }); }
  catch { return null; }
}

function sign(exp, nonce, key) {
  return createHmac("sha256", key).update(`agentteam-file-v1|${exp}|${nonce}`).digest("hex");
}

const same = (a, b) => { const x = Buffer.from(a), y = Buffer.from(b); return x.length === y.length && timingSafeEqual(x, y); };

export function makeToken(env, now = Date.now()) {
  const key = unlockKey(env);
  if (!key) return null;
  const exp = now + LINK_MS, nonce = randomBytes(16).toString("hex");
  return { token: `${exp}.${nonce}.${sign(exp, nonce, key)}`, exp };
}

// "ok", "expired" or "bad". Expiry is checked after the signature, so a forged far-future time is "bad", never "ok".
export function checkToken(t, env, now = Date.now()) {
  const key = unlockKey(env), m = TOKEN.exec(String(t || ""));
  if (!key || !m) return "bad";
  const exp = Number(m[1]);
  if (!same(sign(exp, m[2], key), m[3])) return "bad";
  if (exp <= now || exp > now + LINK_MS + 60_000) return "expired";
  return "ok";
}

export async function makeLink(req, { env = process.env, ip, fetchImpl = fetch, now = Date.now(), salesStore = null } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, now, "at-link", 20)) return json(429, { error: "Too many tries. Please wait a minute." });
  const b = await readJson(req);
  if (b === BIG) return json(413, { error: "That is too long." });
  if (!b || !(await unlockOk(b.unlock, UNLOCKS, { env, store: salesStore, ip, fetchImpl }))) {
    return json(402, { error: "We could not find a paid Agent Team Template in this browser. Use 'Paid already? Restore' with the payment ID from your receipt." });
  }
  const t = makeToken(env, now);
  if (!t) return json(503, { error: `Downloads are not switched on yet. Please write to ${SUPPORT} with your payment ID.` });
  return json(200, { url: `/agent-team/api/file?t=${t.token}`, expires: new Date(t.exp).toISOString(), setup_call: b.unlock.item === "agentteam-setup" });
}

const text = (status, body) => new Response(body + "\n", { status, headers: { "content-type": "text/plain; charset=utf-8",
  "cache-control": "no-store", "x-content-type-options": "nosniff", "referrer-policy": "no-referrer" } });

export async function zipFile(req, { env = process.env, store, ip, now = Date.now() } = {}) {
  if (req.method !== "GET" && req.method !== "HEAD") return text(405, "Use GET.");
  if (limited(ip, now, "at-file", 20)) return text(429, "Too many downloads. Please wait a minute.");
  const t = new URL(req.url).searchParams.get("t");
  if (t && t.length > 120) return text(403, "This download link is not valid.");   // a real token is 111 characters
  const state = checkToken(t, env, now);
  if (state === "expired") return text(410, "This download link has ended (links work for 10 minutes). Open https://kalpalabs.dpdns.org/agent-team/download/ for a new one.");
  if (state !== "ok") return text(403, "This download link is not valid. Open https://kalpalabs.dpdns.org/agent-team/download/ for a new one.");
  let zip = null, meta = null;
  try { const r = store && await store.getWithMetadata(ZIP_KEY, { type: "arrayBuffer" }); zip = r && r.data; meta = r && r.metadata; } catch { zip = null; }
  if (!zip) return text(503, `The download is being prepared. Please try again in an hour or write to ${SUPPORT}.`);
  const name = meta && ZIP_NAME.test(String(meta.name)) ? meta.name : FALLBACK;
  return new Response(req.method === "HEAD" ? null : zip, { status: 200, headers: { "content-type": "application/zip", "cache-control": "private, no-store",
    "content-disposition": `attachment; filename="${name}"`, "x-content-type-options": "nosniff", "referrer-policy": "no-referrer",
    ...(meta && /^[a-f0-9]{64}$/.test(String(meta.sha256)) ? { "x-sha256": meta.sha256 } : {}) } });
}
