// A21 / K-06: deliver a kit after a Razorpay payment. Runtime-agnostic (Web Crypto + a tiny key-value store), wired to
// Cloudflare Pages Functions in /functions/api/. Rules from Razorpay's webhook docs (checked 16 Oct 2026):
//   · X-Razorpay-Signature = HMAC-SHA256(raw body, webhook secret): verify the RAW body, never a re-serialised one
//   · the same event can arrive more than once → x-razorpay-event-id makes it idempotent
//   · events can arrive out of order → only payment.captured (or order.paid) delivers
// Secrets live only in the host's environment: RAZORPAY_WEBHOOK_SECRET, KIT_COPY_URLS (JSON {"kit:tier": "…/copy"}).
import { PDFDocument, StandardFonts, rgb } from "pdf-lib";
import { KITS } from "./kits";
import { alertAkhil, errorId, hmacHex, log, maskEmail, retry, sameString, signLink, withTimeout, type AlertEnv, type Logger, type RetryOpts } from "./guard";

export interface Store { get(k: string): Promise<string | null>; put(k: string, v: string, o?: { expirationTtl?: number }): Promise<void> }
export interface Env extends AlertEnv { RAZORPAY_WEBHOOK_SECRET?: string; KIT_COPY_URLS?: string; DOWNLOAD_LINK_SECRET?: string; store: Store }
export const memoryStore = (): Store => { const m = new Map<string, string>(); return { get: async (k) => m.get(k) ?? null, put: async (k, v) => { m.set(k, v); } }; };

// slug → { name, prices by tier (₹) } straight from the landing-page data, so a price can't differ between page and delivery
export const PRODUCTS: Record<string, { name: string; prices: Record<string, number> }> = Object.fromEntries(
  KITS.map((k) => [k.slug, { name: k.name, prices: Object.fromEntries(k.tiers.filter((t) => t.price > 0).map((t) => [t.id, t.price])) }]));

// A371 limits. Razorpay webhook bodies are a few KB; 64 KiB is generous and still stops a memory/CPU flood.
export const MAX_BODY = 64 * 1024;
export const REPLAY_WINDOW_S = 48 * 3600;   // Razorpay retries for 24 h; anything older than 48 h is a replay or junk
export const FUTURE_SKEW_S = 5 * 60;
export const EVENT_TTL_S = 7 * 24 * 3600;  // dedupe keys outlive the replay window, so an old event can never sneak back in
export const DEADLINE_MS = 4000;           // Razorpay waits 5 s; answer 503 before that so it retries cleanly
const PAY_ID = /^pay_[A-Za-z0-9]{6,40}$/;
const CONSENT = /^(yes|true|1|on|agreed|i agree|accepted)$/i;

/** Strict schema for the parts of a Razorpay event we use. Returns an error string or null. */
export function validateEvent(ev: any): string | null {
  if (!ev || typeof ev !== "object" || Array.isArray(ev)) return "not an object";
  if (typeof ev.event !== "string" || ev.event.length > 64 || !/^[a-z_.]+$/.test(ev.event)) return "bad event name";
  if (ev.created_at !== undefined && (!Number.isInteger(ev.created_at) || ev.created_at < 0)) return "bad created_at";
  if (!["payment.captured", "order.paid"].includes(ev.event)) return null;   // other events are only acknowledged
  const p = ev.payload?.payment?.entity;
  if (!p || typeof p !== "object") return "no payment entity";
  if (typeof p.id !== "string" || !PAY_ID.test(p.id)) return "bad payment id";
  if (!Number.isInteger(p.amount) || p.amount <= 0 || p.amount > 10_000_000) return "bad amount";
  if (typeof p.currency !== "string" || !/^[A-Z]{3}$/.test(p.currency)) return "bad currency";
  if (p.email != null && (typeof p.email !== "string" || p.email.length > 254)) return "bad email";
  if (p.description != null && (typeof p.description !== "string" || p.description.length > 2048)) return "bad description";
  if (p.notes != null && !Array.isArray(p.notes)) {
    if (typeof p.notes !== "object") return "bad notes";
    const e = Object.entries(p.notes);
    if (e.length > 15 || e.some(([k, v]) => k.length > 64 || typeof v !== "string" || v.length > 256)) return "bad notes"; // Razorpay: max 15 notes, 256 chars
  }
  return null;
}

/** Which kit and tier a payment is for: notes {kit, tier} first, else the Payment Page title in the description. */
export function resolveProduct(p: { notes?: Record<string, string> | unknown[]; description?: string | null }) {
  const notes = (p.notes && !Array.isArray(p.notes) ? p.notes : {}) as Record<string, string>;
  if (notes.kit && Object.hasOwn(PRODUCTS, notes.kit)) return { kit: notes.kit, tier: notes.tier === "pro" ? "pro" : "kit" };
  const d = (p.description || "").toLowerCase();
  const k = KITS.find((x) => d.includes(x.name.toLowerCase()) || d.includes(x.slug));
  return k ? { kit: k.slug, tier: /\bpro\b/.test(d) ? "pro" : "kit" } : null;
}

/** A175: the Payment Page must carry a mandatory "I am 18+ or my parent/guardian consents" tick, sent as notes.consent. */
export const hasConsent = (p: { notes?: unknown }) => {
  const n = p.notes && !Array.isArray(p.notes) ? (p.notes as Record<string, string>) : {};
  return CONSENT.test(String(n.consent ?? "").trim());
};

export interface HookOpts { now?: number; log?: Logger; defer?: (p: Promise<unknown>) => void; retry?: RetryOpts; fetchFn?: typeof fetch; deadlineMs?: number }
export type HookResult = { status: number; result: string; errorId?: string; retryAfter?: number };

export async function handleWebhook(raw: string, signature: string, eventId: string, env: Env, o: HookOpts = {}): Promise<HookResult> {
  const lg = o.log ?? log, id = errorId();
  try {
    return await withTimeout(processWebhook(raw, signature, eventId, env, o, lg), o.deadlineMs ?? DEADLINE_MS);
  } catch (e) {
    // store down or too slow: 503 so Razorpay retries (24 h), and Akhil hears about it in his private chat
    lg("error", "webhook.failed", { errorId: id, eventId, reason: e instanceof Error ? e.name + ": " + e.message : "unknown" });
    const a = alertAkhil(env, `Kit webhook failed (error ${id}, event ${eventId || "none"}). Razorpay will retry for 24 h; check Cloudflare KV.`, o.fetchFn);
    o.defer ? o.defer(a) : await a;
    return { status: 503, result: "temporarily unavailable", errorId: id, retryAfter: 60 };
  }
}

async function processWebhook(raw: string, signature: string, eventId: string, env: Env, o: HookOpts, lg: Logger): Promise<HookResult> {
  if (new TextEncoder().encode(raw).length > MAX_BODY) { lg("warn", "webhook.too_large", { bytes: raw.length }); return { status: 413, result: "too large" }; }
  const secret = env.RAZORPAY_WEBHOOK_SECRET || "";
  const sig = (signature || "").trim().toLowerCase();
  if (secret.length < 8 || !/^[0-9a-f]{64}$/.test(sig) || !sameString(await hmacHex(secret, raw), sig)) {
    lg("warn", "webhook.bad_signature", { eventId: eventId.slice(0, 64) }); return { status: 401, result: "bad signature" };
  }
  if (eventId && !/^[A-Za-z0-9_.-]{1,64}$/.test(eventId)) return { status: 400, result: "bad event id" };
  const st = env.store, R = o.retry;
  const get = (k: string) => retry(() => st.get(k), R);
  const put = (k: string, v: string, ttl?: number) => retry(() => st.put(k, v, ttl ? { expirationTtl: ttl } : undefined), R);
  if (eventId && (await get(`evt:${eventId}`))) { lg("info", "webhook.duplicate_event", { eventId }); return { status: 200, result: "duplicate" }; }
  let ev: any; try { ev = JSON.parse(raw); } catch { return { status: 400, result: "bad json" }; }
  const bad = validateEvent(ev);
  if (bad) { lg("warn", "webhook.invalid", { eventId, reason: bad }); return { status: 400, result: "invalid payload" }; }
  const now = Math.floor((o.now ?? Date.now()) / 1000);
  if (ev.created_at !== undefined && (now - ev.created_at > REPLAY_WINDOW_S || ev.created_at - now > FUTURE_SKEW_S)) {
    // signed but outside the window: a replay. Acknowledge (so it is not retried) and deliver nothing.
    lg("warn", "webhook.stale", { eventId, ageS: now - ev.created_at });
    return { status: 200, result: "stale" };
  }
  if (!["payment.captured", "order.paid"].includes(ev.event)) { if (eventId) await put(`evt:${eventId}`, "1", EVENT_TTL_S); return { status: 200, result: "ignored" }; }
  const p = ev.payload.payment.entity;
  if (await get(`pay:${p.id}`)) { if (eventId) await put(`evt:${eventId}`, "1", EVENT_TTL_S); lg("info", "webhook.duplicate_payment", { paymentId: p.id }); return { status: 200, result: "duplicate" }; }
  const prod = resolveProduct(p);
  const price = prod ? PRODUCTS[prod.kit].prices[prod.tier] : undefined;
  const consent = hasConsent(p);
  const ok = !!prod && price !== undefined && p.currency === "INR" && p.amount === price * 100 && consent;
  const reason = ok ? "" : !prod ? "unknown product" : price === undefined || p.currency !== "INR" || p.amount !== price * 100 ? "amount does not match the price" : "no 18+ / guardian consent tick";
  const order = { paymentId: p.id, kit: prod?.kit ?? null, tier: prod?.tier ?? null, amount: p.amount, email: p.email || "", status: ok ? "paid" : "review", reason, at: new Date(now * 1000).toISOString() };
  await put(`pay:${p.id}`, JSON.stringify(order));
  if (eventId) await put(`evt:${eventId}`, "1", EVENT_TTL_S);
  lg("info", ok ? "order.paid" : "order.review", { paymentId: p.id, kit: order.kit, tier: order.tier, amount: p.amount, email: order.email, reason });
  if (!ok) { // dead-letter: a person must look at it (refund or manual delivery); the record has no email in clear
    await put(`dlq:${p.id}`, JSON.stringify({ paymentId: p.id, reason, amount: p.amount, kit: order.kit, email: maskEmail(order.email), at: order.at }));
    const a = alertAkhil(env, `Kit order needs review: ${p.id}, ${reason}, Rs ${p.amount / 100}.`, o.fetchFn);
    o.defer ? o.defer(a) : await a;
  }
  return { status: 200, result: ok ? "delivered" : "review" };
}

/** What the success page may show. Only a paid order gets the copy link and a guide link that expires in 15 min. */
export async function deliveryStatus(paymentId: string, env: Env, o: { now?: number; retry?: RetryOpts } = {}) {
  if (typeof paymentId !== "string" || !PAY_ID.test(paymentId)) return { state: "invalid" as const };
  const raw = await retry(() => env.store.get(`pay:${paymentId}`), o.retry);
  if (!raw) return { state: "pending" as const };                     // webhook not here yet: the page retries
  let ord: any; try { ord = JSON.parse(raw); } catch { return { state: "review" as const }; }
  if (ord.status !== "paid" || !Object.hasOwn(PRODUCTS, ord.kit)) return { state: "review" as const }; // a human checks it
  let urls: Record<string, string> = {}; try { urls = JSON.parse(env.KIT_COPY_URLS || "{}"); } catch { /* misconfigured: no link, page says email us */ }
  return { state: "paid" as const, kit: ord.kit as string, tier: ord.tier as string,
    copyUrl: urls[`${ord.kit}:${ord.tier}`] || null, name: PRODUCTS[ord.kit].name, guideUrl: await signLink("/api/kit-guide", paymentId, env, o.now) };
}

const GUIDE: Record<string, string[]> = {
  "gate-2027": ["1. Open the copy link and tap Make a copy. The sheet is now yours, in your Google Drive.",
    "2. Plan tab: choose your exam date (on your admit card). The countdown updates every day.",
    "3. Syllabus tab: mark topics Not started / Learning / Done. When Done, type the date: revisions come back after 1, 3, 7 and 21 days.",
    "4. Daily log: type your study hours. The streak counts itself. Week tab: hours against your target.",
    "5. Pro: after each mock, count careless and concept mistakes per subject in the Mocks tab. Fix the biggest leak first.",
    "Dates: 6, 7, 13, 14, 20, 21 Feb 2027 (IIT Madras). Always check gate2027.iitm.ac.in. Not an official GATE product."],
  "upsc-2027": ["1. Open the copy link and tap Make a copy.", "2. Plan tab: Prelims is on 23 May 2027 (UPSC calendar).",
    "3. Mark topics as you go; revisions come back after 1, 3, 7 and 21 days.", "Not an official UPSC product. Check upsc.gov.in."],
  "tax-sip-2026-27": ["1. Open the copy link and tap Make a copy.", "2. Tax tab: type your yearly gross salary and age band, then the old-regime deductions you really have.",
    "3. HRA tab only if you pay rent and get HRA. The SIP goal tab uses the return YOU assume: it promises nothing.",
    "4. Self-check tab: every row must say PASS. Tax year 2026-27 rules; above Rs 50 lakh, surcharge is not included.",
    "A calculator, not tax or investment advice."],
};

/** A short guide PDF stamped with the buyer's email and payment ID on every page (discourages forwarding). */
export async function stampedGuide(o: { kit: string; tier: string; email: string; paymentId: string }) {
  const doc = await PDFDocument.create(); const font = await doc.embedFont(StandardFonts.Helvetica); const bold = await doc.embedFont(StandardFonts.HelveticaBold);
  doc.setTitle(`${PRODUCTS[o.kit].name}: guide`); doc.setAuthor("Kalpa Labs"); doc.setSubject(`Licensed to ${o.email} (${o.paymentId})`);
  const ink = rgb(0.098, 0.11, 0.2), hero = rgb(0.11, 0.14, 0.39), muted = rgb(0.36, 0.38, 0.47);
  const latin = (s: string) => s.replace(/[–—]/g, "-").replace(/[‘’]/g, "'").replace(/[“”]/g, '"').replace(/₹/g, "Rs ").replace(/[^\x20-\x7E]/g, "");
  const pages = [[`${PRODUCTS[o.kit].name} (${o.tier === "pro" ? "Kit Pro" : "Kit"})`, "Thank you for buying from Kalpa Labs.", "", "How to start"],
                 ["Help", `Write to aakhiil51458@gmail.com with your payment ID (${o.paymentId}).`, "Refunds within 7 days if the kit isn't as described.", "",
                  "Personal licence: please don't share the copy link or this guide. Institutes can buy a 50-student licence."]];
  pages[0].push(...(GUIDE[o.kit] || []));
  for (const lines of pages) {
    const page = doc.addPage([595.28, 841.89]); let y = 780;
    page.drawRectangle({ x: 0, y: 812, width: 595.28, height: 30, color: hero });
    page.drawText("Kalpa Labs · Kit guide".replace("·", "-"), { x: 40, y: 822, size: 11, font: bold, color: rgb(0.96, 0.95, 0.91) });
    lines.forEach((t, i) => {
      const f = i === 0 ? bold : font, size = i === 0 ? 16 : 11;
      for (const part of wrap(latin(t), 86)) { page.drawText(part, { x: 40, y, size, font: f, color: ink }); y -= size + 7; }
      if (!t) y -= 4;
    });
    page.drawText(latin(`Licensed to ${o.email} - payment ${o.paymentId} - personal use only`), { x: 40, y: 30, size: 9, font, color: muted });
  }
  return doc.save();
}
function wrap(s: string, n: number) { const out: string[] = []; let line = ""; for (const w of s.split(" ")) { if ((line + " " + w).trim().length > n) { out.push(line); line = w; } else line = (line + " " + w).trim(); } if (line || !out.length) out.push(line); return out; }
