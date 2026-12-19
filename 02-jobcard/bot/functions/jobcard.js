/*
 * JobCard WhatsApp webhook (b2.q09). Modelled on 01-botbhai/botbhai/core/functions/whatsapp.js.
 * URL after deploy: https://<jobcard-site>.netlify.app/.netlify/functions/jobcard
 *
 * The technician sends a voice note (or types) after a job. The bot:
 *   signature check → dedupe (Meta retries) → find the technician by his WhatsApp number →
 *   voice note → Supabase Edge Function `transcribe-extract` (Sarvam STT, key stays there) →
 *   parseTranscript() → reply with the card and "✅ Correct / ✏️ Edit" buttons →
 *   on ✅: save customer + job card + invoice (FY number) → English PDF → sent to the technician as a document.
 * Only the technician is messaged; he forwards the bill himself (WhatsApp Business policy: no unsolicited customer messages).
 *
 * Env vars (Netlify → Site configuration → Environment variables; Akhil sets them, never Claude):
 *   WA_VERIFY_TOKEN       any word, also typed into Meta's webhook settings
 *   WA_ACCESS_TOKEN       Meta System User token (secret)
 *   WA_APP_SECRET         Meta app secret, REQUIRED in production (X-Hub-Signature-256)
 *   SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY   JobCard Supabase project (secret key)
 */
import crypto from "node:crypto";
import { parseTranscript } from "../../lib/parse.mjs";
import { computeInvoice, invoicePDF, upiLink, SAC } from "../../lib/invoice.mjs";
import { cardQuota, istMonth, voiceQuota } from "../../lib/quota.mjs";
import ops from "../../lib/opsalert.cjs";

const GRAPH = "https://graph.facebook.com/v21.0";
const IGNORE = new Set(["reaction", "system", "unsupported", "ephemeral", "request_welcome", "order"]);
const MAX_VOICE_S = 120; // research a4: cap notes at about 2 min

// ---------------------------------------------------------------- small I/O helpers
const env = (k) => process.env[k] || "";
// Every outbound call has a timeout; only reads (GET) retry, with exponential backoff, on a network error, timeout, 429 or
// 5xx (a retried write could save a bill twice or message twice).
export async function fetchRetry(url, opts = {}, { timeoutMs = 8000, retries } = {}) {
  const tries = 1 + (retries ?? ((opts.method || "GET") === "GET" ? 2 : 0));
  const wait = (a) => new Promise((r) => setTimeout(r, process.env.NO_DELAY ? 0 : 250 * 2 ** a + Math.floor(Math.random() * 100)));
  for (let attempt = 0; ; attempt++) {
    try {
      const r = await fetch(url, { ...opts, signal: AbortSignal.timeout(timeoutMs) });
      if (attempt + 1 < tries && (r.status === 429 || r.status >= 500)) { await wait(attempt); continue; }
      return r;
    } catch (e) { if (attempt + 1 >= tries) throw e; await wait(attempt); }
  }
}
export async function db(path, { method = "GET", body, prefer } = {}) {
  const r = await fetchRetry(`${env("SUPABASE_URL")}/rest/v1/${path}`, { method, body: body === undefined ? undefined : JSON.stringify(body),
    headers: { apikey: env("SUPABASE_SERVICE_ROLE_KEY"), Authorization: `Bearer ${env("SUPABASE_SERVICE_ROLE_KEY")}`, "Content-Type": "application/json", ...(prefer ? { Prefer: prefer } : {}) } });
  if (!r.ok) throw new Error(`db ${method} ${path.split("?")[0]} ${r.status}`);
  const t = await r.text(); return t ? JSON.parse(t) : null;
}
// Every row of a list, page by page (Kalpa check 111): Supabase cuts one reply at 1,000 rows.
export async function dbAll(path, { page = 500, max = 20000 } = {}) {
  const sep = path.includes("?") ? "&" : "?", order = /[?&]order=/.test(path) ? "" : "&order=id.asc", out = [];
  for (let off = 0; off < max; off += page) {
    const rows = (await db(`${path}${sep}limit=${page}&offset=${off}${order}`)) || [];
    out.push(...rows);
    if (rows.length < page) break;
  }
  return out;
}
const rpc = (fn, args) => db(`rpc/${fn}`, { method: "POST", body: args });
async function graph(path, { method = "GET", body, form } = {}) {
  const r = await fetchRetry(`${GRAPH}/${path}`, { method, body: form || (body && JSON.stringify(body)),
    headers: { Authorization: `Bearer ${env("WA_ACCESS_TOKEN")}`, ...(form ? {} : { "Content-Type": "application/json" }) } }, { timeoutMs: 10000 });
  if (!r.ok) throw new Error(`graph ${path} ${r.status}`);
  return r.json();
}
const send = (pnid, to, msg) => graph(`${pnid}/messages`, { method: "POST", body: { messaging_product: "whatsapp", to, ...msg } });
const sendText = (pnid, to, text) => send(pnid, to, { type: "text", text: { body: text.slice(0, 4096) } });
const json = (statusCode, o) => ({ statusCode, headers: { "Content-Type": "application/json" }, body: JSON.stringify(o) });

export function validSignature(event) {
  const secret = env("WA_APP_SECRET");
  if (!secret) return env("ALLOW_UNSIGNED") === "1"; // first local test only; never in production
  const sig = (event.headers || {})["x-hub-signature-256"] || "";
  const raw = event.isBase64Encoded ? Buffer.from(event.body, "base64") : Buffer.from(event.body || "");
  const expected = "sha256=" + crypto.createHmac("sha256", secret).update(raw).digest("hex");
  return sig.length === expected.length && crypto.timingSafeEqual(Buffer.from(sig), Buffer.from(expected));
}
// A312: one Telegram line to Akhil per error kind per hour; the hour slot is claimed in the same table so many copies send once.
export const opsAlert = (fn, err) => ops.alertOps({ app: "JobCard", fn, err }, { allow: (key) => firstTime(`${key}:${Math.floor(Date.now() / 3600000)}`) });
async function firstTime(id) { // insert-or-ignore; an empty result means we saw this message already
  const rows = await db("wa_processed?on_conflict=id", { method: "POST", body: { id }, prefer: "resolution=ignore-duplicates,return=representation" });
  return Array.isArray(rows) && rows.length > 0;
}

// ---------------------------------------------------------------- words the technician sees (te / hi / en)
const S = {
  en: { unknown: "This number isn't registered with JobCard yet. Sign up in the JobCard app, then send your job as a voice note.",
        deaf: "Sorry, I couldn't hear that note. Please type the job, e.g. \"Split AC gas refill 2500, customer Sita 9000033333\".",
        long: "That note is longer than 2 minutes. Please send a shorter one (just the work and the amounts).",
        check: "Please check this job card:", ok: "✅ Correct", edit: "✏️ Edit",
        editAsk: "Send the change as a voice note or text, e.g. \"capacitor 450\" or \"customer Sita 9000033333\".",
        needRates: "I still need the amount for:", needParts: "I didn't hear any work or amounts. Please say what you did and the price.",
        saved: "Saved. Bill {no} for {amt} is below — forward it to the customer.", none: "No job card is waiting. Send a voice note after the job.",
        noPdf: "Saved bill {no} for {amt}. Open the JobCard app to share the Telugu bill.",
        quota: "You've used this month's {min} voice minutes. Please type the job instead.",
        cards: "The free plan makes {n} bills a month and this month's are used. You can make bills again from the 1st.",
        error: "Sorry, something went wrong on our side. Check the Bills tab in the JobCard app, then send the job again if it isn't there." },
  te: { unknown: "ఈ నంబర్ JobCard లో లేదు. ముందు JobCard యాప్‌లో చేరండి, తర్వాత పని వివరాలు వాయిస్ నోట్‌గా పంపండి.",
        deaf: "క్షమించండి, వాయిస్ నోట్ వినిపించలేదు. పని టైప్ చేయండి, ఉదా. \"Split AC gas refill 2500, customer Sita 9000033333\".",
        long: "నోట్ 2 నిమిషాల కంటే ఎక్కువ ఉంది. పని, ధరలు మాత్రమే చెప్పి చిన్న నోట్ పంపండి.",
        check: "ఈ జాబ్ కార్డ్ సరిచూడండి:", ok: "✅ సరైనది", edit: "✏️ మార్చు",
        editAsk: "మార్పు వాయిస్ లేదా టెక్స్ట్‌గా పంపండి, ఉదా. \"capacitor 450\".",
        needRates: "వీటి ధర ఇంకా కావాలి:", needParts: "పని లేదా ధరలు వినిపించలేదు. ఏం చేశారో, ధర ఎంతో చెప్పండి.",
        saved: "సేవ్ అయింది. బిల్ {no}, మొత్తం {amt} కింద ఉంది — కస్టమర్‌కి ఫార్వర్డ్ చేయండి.", none: "ఏ జాబ్ కార్డ్ పెండింగ్‌లో లేదు. పని అయ్యాక వాయిస్ నోట్ పంపండి.",
        noPdf: "బిల్ {no} ({amt}) సేవ్ అయింది. తెలుగు బిల్ కోసం JobCard యాప్ ఓపెన్ చేయండి.",
        quota: "ఈ నెల {min} వాయిస్ నిమిషాలు అయిపోయాయి. పని టైప్ చేసి పంపండి.",
        cards: "ఫ్రీ ప్లాన్‌లో నెలకు {n} బిల్లులు మాత్రమే, ఈ నెలవి అయిపోయాయి. 1వ తేదీ నుంచి మళ్ళీ బిల్లులు చేయవచ్చు.",
        error: "క్షమించండి, మా వైపు ఏదో తప్పు జరిగింది. JobCard యాప్‌లో బిల్లుల ట్యాబ్ చూడండి; బిల్ లేకపోతే పని మళ్ళీ పంపండి." },
  // Tenglish and Hinglish (Akhil, 5 Nov 2026: every Kalpa bot speaks 5 languages), casual like a fellow technician.
  "te-latn": { unknown: "Ee number JobCard lo inka register avvaledu. Mundu JobCard app lo sign up cheyyandi, tarvata job ni voice note ga pampandi.",
        deaf: "Sorry, aa note sariga vinapadaledu. Job ni type cheyyandi, e.g. \"Split AC gas refill 2500, customer Sita 9000033333\".",
        long: "Aa note 2 nimishala kanna ekkuva undi. Chinna note pampandi (pani, amounts matrame).",
        check: "Ee job card okasari chudandi:", ok: "✅ Correct", edit: "✏️ Edit",
        editAsk: "Marpu ni voice note leda text ga pampandi, e.g. \"capacitor 450\" leda \"customer Sita 9000033333\".",
        needRates: "Veetiki amount inka kavali:", needParts: "Pani leda amounts emi vinapadaledu. Emi chesaro, entha ani cheppandi.",
        saved: "Save ayindi. Bill {no}, {amt} kinda undi, customer ki forward cheyyandi.", none: "Ippudu ye job card wait cheyatledu. Job ayyaka voice note pampandi.",
        noPdf: "Bill {no}, {amt} save ayindi. Telugu bill share cheyyadaniki JobCard app open cheyyandi.",
        quota: "Ee nela {min} voice nimishalu ayipoyayi. Job ni type chesi pampandi.",
        cards: "Free plan lo nelaki {n} bills, ee nelavi ayipoyayi. 1st nundi malli bills cheyochu.",
        error: "Sorry, maa vaipu edo problem vachindi. JobCard app lo Bills tab chudandi; bill lekapothe job malli pampandi." },
  "hi-latn": { unknown: "Yeh number abhi JobCard mein registered nahi hai. Pehle JobCard app mein sign up kariye, phir job voice note mein bhejiye.",
        deaf: "Sorry, woh note sun nahi paya. Job type kar dijiye, jaise \"Split AC gas refill 2500, customer Sita 9000033333\".",
        long: "Yeh note 2 minute se lamba hai. Chhota note bhejiye (bas kaam aur amount).",
        check: "Yeh job card ek baar check kar lijiye:", ok: "✅ Sahi hai", edit: "✏️ Badlo",
        editAsk: "Badlav voice note ya text mein bhejiye, jaise \"capacitor 450\" ya \"customer Sita 9000033333\".",
        needRates: "Inka amount abhi chahiye:", needParts: "Koi kaam ya amount sunai nahi diya. Kya kaam kiya aur kitne ka, bataiye.",
        saved: "Save ho gaya. Bill {no}, {amt} neeche hai, customer ko forward kar dijiye.", none: "Abhi koi job card wait nahi kar raha. Kaam ke baad voice note bhejiye.",
        noPdf: "Bill {no}, {amt} save ho gaya. Telugu bill share karne ke liye JobCard app kholiye.",
        quota: "Is mahine ke {min} voice minute khatam. Job type karke bhej dijiye.",
        cards: "Free plan mein mahine ke {n} bill hote hain, is mahine ke ho gaye. 1 tareekh se phir bill bana sakte hain.",
        error: "Sorry, hamari taraf kuch gadbad hui. JobCard app mein Bills tab dekhiye; bill nahi hai to job phir bhejiye." },
  hi: { unknown: "यह नंबर JobCard में नहीं है। पहले JobCard ऐप में जुड़ें, फिर काम का वॉइस नोट भेजें।",
        deaf: "माफ़ कीजिए, वॉइस नोट सुनाई नहीं दिया। काम टाइप करें, जैसे \"Split AC gas refill 2500, customer Sita 9000033333\"।",
        long: "नोट 2 मिनट से लंबा है। सिर्फ़ काम और दाम बताकर छोटा नोट भेजें।",
        check: "यह जॉब कार्ड जाँच लें:", ok: "✅ सही है", edit: "✏️ बदलें",
        editAsk: "बदलाव वॉइस या टेक्स्ट में भेजें, जैसे \"capacitor 450\"।",
        needRates: "इनका दाम अभी चाहिए:", needParts: "काम या दाम सुनाई नहीं दिया। क्या किया और कितने का, बताइए।",
        saved: "सेव हो गया। बिल {no}, कुल {amt} नीचे है — ग्राहक को फ़ॉरवर्ड करें।", none: "कोई जॉब कार्ड बाकी नहीं है। काम के बाद वॉइस नोट भेजें।",
        noPdf: "बिल {no} ({amt}) सेव हो गया। हिंदी/तेलुगु बिल के लिए JobCard ऐप खोलें।",
        quota: "इस महीने के {min} वॉइस मिनट खत्म हो गए। काम टाइप करके भेजें।",
        cards: "फ़्री प्लान में महीने के {n} बिल होते हैं, इस महीने के हो गए। 1 तारीख से फिर बिल बना सकते हैं।",
        error: "माफ़ कीजिए, हमारी तरफ़ कुछ गड़बड़ हुई। JobCard ऐप में बिल टैब देखें; बिल न हो तो काम फिर से भेजें।" },
};
const say = (lang, key, vars = {}) => (S[lang] || S.en)[key].replace(/\{(\w+)\}/g, (_, k) => vars[k]);
const rs = (rupees) => "₹" + Number(rupees).toLocaleString("en-IN");
const LABEL = { split_ac: "Split AC", window_ac: "Window AC", cassette_ac: "Cassette AC", ac: "AC", fridge: "Fridge", washing_machine: "Washing machine" };

/** The card as the technician reads it. The total is always the sum of the parts, never the spoken number. */
export function cardText(card, lang = "en") {
  const c = card.customer || {}; const lines = [say(lang, "check")];
  lines.push(`👤 ${c.name || "—"}${c.phone ? " · " + c.phone : ""}${c.area ? " · " + c.area : ""}`);
  lines.push(`🔧 ${[LABEL[card.appliance] || card.appliance, card.brand, card.capacity_tons && card.capacity_tons + " ton"].filter(Boolean).join(" · ") || "—"}`);
  for (const p of card.parts) lines.push(`• ${p.desc}${p.qty > 1 ? " × " + p.qty : ""}: ${p.rate == null ? "?" : rs(p.rate)}`);
  lines.push(`*Total: ${rs(partsTotal(card))}*`);
  if (card.total != null && card.total !== partsTotal(card)) lines.push(`⚠️ You said ${rs(card.total)}; the items add up to ${rs(partsTotal(card))}.`);
  if (card.next_service) lines.push(`📅 Next service: ${card.next_service}`);
  return lines.join("\n");
}
const partsTotal = (card) => card.parts.reduce((s, p) => s + (p.rate || 0) * (p.qty || 1), 0);

/** An edit note changes only what it mentions: new parts are added, a part said again gets its new amount. */
export function mergeCard(prev, next) { // eng-check: ok proto: keys land on this one copy (a __proto__ key swaps only its prototype), never on Object.prototype
  const out = { ...prev, customer: { ...prev.customer } };
  for (const [k, v] of Object.entries(next.customer || {})) if (v) out.customer[k] = v;
  for (const k of ["appliance", "brand", "capacity_tons", "next_service"]) if (next[k] != null) out[k] = next[k];
  out.issues = [...new Set([...(prev.issues || []), ...(next.issues || [])])];
  out.parts = prev.parts.map((p) => ({ ...p }));
  for (const p of next.parts) { const same = out.parts.find((q) => q.desc === p.desc); if (same) { if (p.rate != null) same.rate = p.rate; } else out.parts.push(p); }
  out.total = next.total ?? null; // a spoken total belongs to the note it was spoken in
  out.notes = [prev.notes, next.notes].filter(Boolean).join(" | ");
  return out;
}

// ---------------------------------------------------------------- voice → text
async function transcribe(mediaId, lang) { // returns { text, seconds } or null
  try {
    const meta = await graph(mediaId);
    // the media link comes from Graph; only follow an https link, and never send our token anywhere else
    if (!/^https:\/\/[^/]+\.(fbsbx\.com|fbcdn\.net|whatsapp\.net)\//.test(String(meta.url || ""))) return null;
    const media = await fetchRetry(meta.url, { headers: { Authorization: `Bearer ${env("WA_ACCESS_TOKEN")}` } }, { timeoutMs: 10000 });
    if (!media.ok || Number(media.headers?.get?.("content-length") || 0) > 16 * 1024 * 1024) return null; // WhatsApp audio is <= 16 MB
    const audio = Buffer.from(await media.arrayBuffer());
    const r = await fetch(`${env("SUPABASE_URL")}/functions/v1/transcribe-extract`, { method: "POST", signal: AbortSignal.timeout(20000),
      headers: { Authorization: `Bearer ${env("SUPABASE_SERVICE_ROLE_KEY")}`, "Content-Type": "application/json" },
      body: JSON.stringify({ audio_base64: audio.toString("base64"), mime: meta.mime_type || "audio/ogg", lang: `${String(lang).split("-")[0]}-IN` }) });
    if (!r.ok) return null;
    const out = await r.json(); return out && typeof out.text === "string" ? { text: out.text, seconds: Math.ceil(Number(out.seconds) || 0) } : null;
  } catch { return null; }
}

// ---------------------------------------------------------------- confirm → save → PDF
// One database call (migrations/0003_save_bill.sql): customer upsert, job card, the next FY number and the invoice are saved
// together or not at all, so a failure never leaves a gap in the GST series or a half-saved job (audit 17 Dec 2026, check 20).
async function saveJob(tech, card) {
  const c = card.customer || {};
  const sac = (card.issues || []).includes("installation") ? SAC.install : SAC.home;
  const t = computeInvoice({ kind: tech.gst_kind || "unregistered", lines: card.parts.map((p) => ({ desc: p.desc, sac, qty: p.qty || 1, rate: p.rate })),
    supplierState: tech.state || "Telangana", placeOfSupply: tech.state || "Telangana" });
  const today = new Date(Date.now() + 330 * 60000).toISOString().slice(0, 10); // IST date
  const saved = await rpc("save_job_and_invoice", { p_tech: tech.id, p_date: today,
    p_customer: c.phone || c.name ? { name: c.name || null, phone: c.phone || null, area: c.area || null } : null,
    p_job: { appliance: card.appliance || null, brand: card.brand || null, capacity_tons: card.capacity_tons || null, issues: card.issues || [], parts: card.parts,
      transcript: card.notes || null, next_service: card.next_service || null },
    p_bill: { kind: t.kind, lines: card.parts, taxable_paise: t.taxable, cgst_paise: t.cgst, sgst_paise: t.sgst, igst_paise: t.igst, payable_paise: t.payable,
      place_of_supply: t.placeOfSupply } });
  if (!saved || !saved.number) throw new Error("save_job_and_invoice returned no number");
  return { number: saved.number, t, customer: { name: c.name || "Customer", phone: c.phone || "", address: c.area || "" }, date: today };
}

async function billPdf(tech, saved) {
  const inv = { number: saved.number, date: saved.date, customer: saved.customer,
    supplier: { name: tech.business_name || tech.name, address: tech.address || "", phone: "+91 " + tech.phone, gstin: tech.gstin || "", udyam: tech.udyam || "" } };
  let qrPng;
  if (tech.upi_vpa) try { const QR = (await import("qrcode")).default; qrPng = await QR.toBuffer(upiLink({ vpa: tech.upi_vpa, name: inv.supplier.name, amountPaise: saved.t.payable, invoice: saved.number })); } catch { /* no QR is fine */ }
  try { return await invoicePDF(inv, saved.t, { qrPng }); } catch { return null; } // Telugu names: the app prints the bilingual bill instead
}

async function sendPdf(pnid, to, bytes, filename, caption) {
  const form = new FormData();
  form.append("messaging_product", "whatsapp"); form.append("type", "application/pdf");
  form.append("file", new Blob([bytes], { type: "application/pdf" }), filename);
  const { id } = await graph(`${pnid}/media`, { method: "POST", form });
  return send(pnid, to, { type: "document", document: { id, filename, caption } });
}

// ---------------------------------------------------------------- one message
function intentOf(msg) {
  if (msg.type === "interactive") { const r = msg.interactive.button_reply || {}; return r.id === "jc:ok" ? "ok" : r.id === "jc:edit" ? "edit" : null; }
  if (msg.type === "button") return /✅|correct|ok/i.test(msg.button.text || "") ? "ok" : null;
  if (msg.type === "text" && /^\s*(✅|ok|okay|yes|correct|sari|సరే|సరైనది|haan|हाँ|ठीक)\s*[.!]*\s*$/i.test(msg.text.body)) return "ok";
  return null;
}

async function handleMessage(pnid, msg) {
  const from = msg.from; const phone10 = String(from).replace(/^91/, "");
  let tech;
  try { [tech] = await db(`technicians?phone=eq.${encodeURIComponent(phone10)}&select=*&limit=1`); }
  catch (err) { await sendText(pnid, from, S.en.error + "\n\n" + S.te.error).catch(() => {}); throw err; }
  if (!tech) { // answer an unknown number once a day, not every message (check 2: no free reply loop for spammers)
    if (!(await firstTime(`unknown:${phone10}:${new Date(Date.now() + 330 * 60000).toISOString().slice(0, 10)}`))) return;
    return sendText(pnid, from, S.en.unknown + "\n\n" + S.te.unknown);
  }
  try { return await handleFor(pnid, msg, tech); }
  catch (err) { // never leave the technician guessing whether the bill went through (check 9)
    await sendText(pnid, from, say(tech.language || "te", "error")).catch(() => {});
    throw err;
  }
}

async function handleFor(pnid, msg, tech) {
  const from = msg.from; const lang = tech.language || "te";
  const [sess] = await db(`bot_sessions?technician_id=eq.${tech.id}&select=pending,updated_at&limit=1`);
  const pending = sess && sess.pending;
  const keep = (card) => db("bot_sessions?on_conflict=technician_id", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal",
    body: { technician_id: tech.id, pending: card, updated_at: new Date().toISOString() } });

  const intent = intentOf(msg);
  if (intent === "edit") return sendText(pnid, from, say(lang, "editAsk"));
  if (intent === "ok") {
    if (!pending) return sendText(pnid, from, say(lang, "none"));
    const unpriced = pending.parts.filter((p) => p.rate == null);
    if (!pending.parts.length) return sendText(pnid, from, say(lang, "needParts"));
    if (unpriced.length) return sendText(pnid, from, `${say(lang, "needRates")} ${unpriced.map((p) => p.desc).join(", ")}`);
    const cq = cardQuota(tech.plan, (await db(`job_cards?technician_id=eq.${tech.id}&visited_at=gte.${encodeURIComponent(istMonth() + "T00:00:00+05:30")}&select=id`)).length);
    if (cq.blocked) return sendText(pnid, from, say(lang, "cards", { n: cq.limit }));
    // Take the card in one UPDATE (compare-and-set on updated_at) so a double-tapped ✅ bills once (A313 load test).
    const took = await db(`bot_sessions?technician_id=eq.${tech.id}&updated_at=eq.${encodeURIComponent(sess.updated_at)}`, { method: "PATCH", prefer: "return=representation",
      body: { pending: null, updated_at: new Date().toISOString() } });
    if (!took || !took.length) return sendText(pnid, from, say(lang, "none"));
    let saved; try { saved = await saveJob(tech, pending); } catch (e) { await keep(pending); throw e; }
    const amt = rs(saved.t.payable / 100); const bytes = await billPdf(tech, saved);
    if (!bytes) return sendText(pnid, from, say(lang, "noPdf", { no: saved.number, amt }));
    await sendText(pnid, from, say(lang, "saved", { no: saved.number, amt }));
    return sendPdf(pnid, from, bytes, `${saved.number.replace(/\//g, "-")}.pdf`, `${saved.customer.name} · ${amt}`);
  }

  let text = msg.type === "text" ? msg.text.body : "";
  if (msg.type === "audio") {
    const [use] = await db(`usage_minutes?technician_id=eq.${tech.id}&month=eq.${istMonth()}&select=seconds&limit=1`);
    const vq = voiceQuota(tech.plan, use && use.seconds);
    if (vq.blocked) return sendText(pnid, from, say(lang, "quota", { min: vq.limitSeconds / 60 }));
    const heard = await transcribe(msg.audio.id, lang);
    if (heard && heard.seconds) await rpc("add_usage", { p_tech: tech.id, p_seconds: heard.seconds }).catch(() => {});
    if (heard && heard.seconds > MAX_VOICE_S) return sendText(pnid, from, say(lang, "long"));
    text = heard ? heard.text : "";
    if (!text.trim()) return sendText(pnid, from, say(lang, "deaf"));
  }
  if (!text.trim()) return sendText(pnid, from, say(lang, "deaf"));

  const parsed = parseTranscript(text);
  const card = pending ? mergeCard(pending, parsed) : parsed;
  await keep(card);
  if (!card.parts.length) return sendText(pnid, from, say(lang, "needParts"));
  return send(pnid, from, { type: "interactive", interactive: { type: "button", body: { text: cardText(card, lang).slice(0, 1024) },
    action: { buttons: [{ type: "reply", reply: { id: "jc:ok", title: say(lang, "ok") } }, { type: "reply", reply: { id: "jc:edit", title: say(lang, "edit") } }] } } });
}

export async function handler(event) {
  if (event.httpMethod === "GET") { // Meta verifies the webhook once
    const q = event.queryStringParameters || {};
    const want = env("WA_VERIFY_TOKEN"), got = String(q["hub.verify_token"] || ""), challenge = String(q["hub.challenge"] || "");
    const h = (s) => crypto.createHash("sha256").update(s).digest(); // constant-time compare; only a plain challenge is echoed, as text
    if (q["hub.mode"] === "subscribe" && want && got && crypto.timingSafeEqual(h(got), h(want)) && /^[A-Za-z0-9_-]{1,128}$/.test(challenge))
      return { statusCode: 200, headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" }, body: challenge };
    return { statusCode: 403, headers: { "Content-Type": "text/plain; charset=utf-8" }, body: "forbidden" };
  }
  if (event.httpMethod !== "POST") return json(405, { error: "method" });
  if (!validSignature(event)) return json(401, { error: "bad signature" });
  let body; try { body = JSON.parse(event.isBase64Encoded ? Buffer.from(event.body, "base64").toString() : event.body || "{}"); } catch { return json(400, { error: "bad json" }); }
  for (const entry of body.entry || []) for (const change of entry.changes || []) {
    const v = change.value || {}; const pnid = v.metadata && v.metadata.phone_number_id;
    for (const msg of v.messages || []) {
      try {
        if (IGNORE.has(msg.type)) continue;
        if (!(await firstTime(msg.id))) continue; // Meta retry: already handled
        await handleMessage(pnid, msg);
      } catch (err) { console.error("jobcard", err.message); await opsAlert("jobcard", err); }
    }
  }
  return json(200, { ok: true }); // always 200 fast, or Meta retries
}
