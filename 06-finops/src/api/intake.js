// A203: free X-ray intake (company, work email, usage export + DPDP consent).
// Web-standard fetch handler like ingest.js (Supabase Edge Function, Cloudflare Worker or Node 18+). No dependencies.
// `store.save(row)` keeps the row until `delete_after` (14 days, the landing page promise) and returns an id.
// Not deployed (rule 9): goes live only on Akhil's "go".
import { sha256Hex } from './ingest.js';

export const MAX_BYTES = 5 * 1024 * 1024;
export const KEEP_DAYS = 14;
const FREE_MAIL = new Set(['gmail.com', 'googlemail.com', 'yahoo.com', 'yahoo.co.in', 'outlook.com', 'hotmail.com',
  'live.com', 'icloud.com', 'rediffmail.com', 'proton.me', 'protonmail.com', 'aol.com', 'zoho.com', 'yandex.com']);
const BANNED = ['prompt', 'prompts', 'response', 'completion', 'messages', 'content', 'input_text', 'output_text',
  'gen_ai.prompt', 'gen_ai.completion', 'reply', 'question', 'answer'];
const EMAIL = /[\w.+-]{1,64}@[\w-]{1,63}(\.[\w-]{1,63})+/;  // bounded: unbounded form was quadratic on long runs (audit 4 Dec 2026)
// A phone number stands on its own: no letter, digit, _ or decimal point touching it. The old (?<!\d) form matched digit
// runs inside hex hashes (audit 17 Dec 2026: 148 of 200 clean files with SHA-256 ids were refused).
// A UUID can end in 12 digits that start with 91 (about 1 id in 65,000, so 1 clean file of 1,000 ids in 65 was refused, 24 Dec 2026).
const PHONE = /(?<![\w.]|-[\da-fA-F]{4}-[\da-fA-F]{4}-)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\w|\.\d)/;
// Langfuse and similar exports keep the prompt and reply under plain "input"/"output" keys (numbers under
// usageDetails.input are token counts and stay allowed), and the raw end-user id under "userId".
const TEXT_KEYS = new Set(['input', 'output']);
const USER_KEYS = new Set(['userid', 'user_id']);
// a one-way hash or random id: hex (12+ chars, optional short prefix like c_) or a UUID
const HASHED = /^(?:[a-z]{1,8}[_-])?[0-9a-f]{12,128}$|^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const NUMBER = /^-?\d+(\.\d+)?(e[+-]?\d+)?$/i;

const json = (status, body, extra = {}) => new Response(JSON.stringify(body), {
  status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store', ...extra } });

/** Field errors in the words the form shows; {} when all good. */
export function checkFields({ company = '', email = '', consent = '' }, file) {
  const e = {}, c = String(company).trim(), m = String(email).trim().toLowerCase();
  // `, $( and ${ never appear in a real company name and are how shell commands hide in text (audit 17 Dec 2026)
  if (c.length < 2 || c.length > 120 || /[\u0000-\u001f\u007f<>`]|\$[({]/.test(c)) e.company = 'Enter your company name (2 to 120 characters).';
  if (m.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(m)) e.email = 'Enter a valid email, like name@yourcompany.in.';
  else if (FREE_MAIL.has(m.split('@')[1])) e.email = 'Use your work email, not a personal Gmail or Yahoo address.';
  if (!file || typeof file === 'string') e.file = 'Choose your usage export file (CSV or JSON).';
  else if (!/\.(csv|json|jsonl)$/i.test(file.name || '')) e.file = 'Upload a CSV or JSON export (.csv, .json or .jsonl).';
  else if (!file.size) e.file = 'That file is empty. Export last month\'s usage and try again.';
  else if (file.size > MAX_BYTES) e.file = 'That file is over 5 MB. Export one month only.';
  if (consent !== 'yes') e.consent = 'Tick the box so we may use the file for your X-ray.';
  return e;
}

/** Split CSV text into rows of cells (quotes and "" escapes handled); at most `max` rows. */
function csvRows(text, delim, max = 5000) {
  const rows = []; let row = [], cur = '', q = false;
  for (let i = 0; i < text.length && rows.length < max; i++) {
    const c = text[i];
    if (q) { if (c === '"' && text[i + 1] === '"') { cur += '"'; i++; } else if (c === '"') q = false; else cur += c; }
    else if (c === '"') q = true;
    else if (c === delim) { row.push(cur); cur = ''; }
    else if (c === '\n' || c === '\r') { if (c === '\r' && text[i + 1] === '\n') i++; row.push(cur); rows.push(row); row = []; cur = ''; }
    else cur += c;
  }
  if (rows.length < max && (cur || row.length)) { row.push(cur); rows.push(row); }
  return rows;
}

const TEXT_MSG = (k) => `Your file has prompt or reply text under "${k}". Remove the input and output text, then upload again. We only need model, tokens, time, feature and a hashed customer id.`;
const USER_MSG = (k) => `Your file has raw customer ids under "${k}". Replace each customer id with a one-way hash first, then upload again.`;

/** Prompt text under input/output, or raw ids under userId: the error text, or null. */
function scanFields(text) {
  const t = text.trimStart();
  if (t[0] === '{' || t[0] === '[') {
    // JSON / JSONL: look at the value after each "input" / "output" / "userId" key (any nesting level)
    const re = /"(input|output|userId|user_id)"\s*:\s*("(?:[^"\\]|\\.)*"|[[{])/gi;
    for (const m of text.matchAll(re)) {
      const k = m[1], key = k.toLowerCase(), v = m[2];
      if (TEXT_KEYS.has(key) && v !== '""') return TEXT_MSG(k);   // a string, object or list: prompt or reply text
      if (USER_KEYS.has(key) && v[0] === '"') {
        let s; try { s = JSON.parse(v); } catch { s = v.slice(1, -1); }
        if (s.trim() && !HASHED.test(s.trim())) return USER_MSG(k);
      }
    }
    return null;
  }
  const first = text.slice(0, 2000).split(/\r?\n/, 1)[0];
  const delim = [',', ';', '\t'].reduce((a, d) => (first.split(d).length > first.split(a).length ? d : a), ',');
  const rows = csvRows(text, delim);
  const head = (rows[0] || []).map((h) => h.trim());
  for (let col = 0; col < head.length; col++) {
    const key = head[col].toLowerCase();
    if (!TEXT_KEYS.has(key) && !USER_KEYS.has(key)) continue;
    for (let r = 1; r < rows.length; r++) {
      const v = (rows[r][col] || '').trim();
      if (!v) continue;
      if (TEXT_KEYS.has(key) && !NUMBER.test(v)) return TEXT_MSG(head[col]);
      if (USER_KEYS.has(key) && !HASHED.test(v)) return USER_MSG(head[col]);
    }
  }
  return null;
}

/** Refuse prompts, replies and raw personal data. Returns the error text or null. */
export function scanExport(text) {
  const head = text.slice(0, 2000).split(/\r?\n/, 1)[0].toLowerCase().split(/[,;\t]/).map((s) => s.trim().replace(/^"|"$/g, ''));
  const keys = [...text.matchAll(/"([\w.]+)"\s*:/g)].map((k) => k[1].toLowerCase());
  const hit = BANNED.find((b) => head.includes(b) || keys.includes(b));
  if (hit) return `Your file has a "${hit}" column. Remove prompt and reply columns, then upload again. We only need model, tokens, time, feature and a hashed customer id.`;
  const field = scanFields(text);
  if (field) return field;
  if (EMAIL.test(text)) return 'Your file has customer email addresses. Replace customer ids with a one-way hash first, then upload again.';
  if (PHONE.test(text)) return 'Your file has phone numbers. Replace customer ids with a one-way hash first, then upload again.';
  return null;
}

/** Fixed-window limiter: `max` uploads per `windowMs` per key. In memory, one per warm worker, and bounded: at most
 * `maxKeys` addresses are kept; expired ones are dropped first, then the oldest (audit 17 Dec 2026: the map never shrank). */
export function makeLimiter(max = 5, windowMs = 3600e3, maxKeys = 5000) {
  const hits = new Map();
  const make = (key, now) => {
    if (hits.size >= maxKeys) {
      for (const [k, h] of hits) if (now - h.start >= windowMs) hits.delete(k);
      while (hits.size >= maxKeys) hits.delete(hits.keys().next().value); // Map keeps insertion order: oldest first
    }
    hits.set(key, { start: now, n: 1 });
  };
  const limit = (key, now) => {
    const h = hits.get(key);
    if (!h || now - h.start >= windowMs) { hits.delete(key); make(key, now); return 0; }
    if (h.n >= max) return Math.ceil((h.start + windowMs - now) / 1000);
    h.n += 1; return 0;
  };
  limit.size = () => hits.size;
  return limit;
}
const shared = makeLimiter();

/** The caller's address as the host saw it. Only a value the platform sets can be trusted: Netlify passes context.ip
 * (and sets x-nf-client-connection-ip, overwriting any client copy). X-Forwarded-For and CF-Connecting-IP are not read:
 * a client can send any value there and get a fresh limit each time (audit 17 Dec 2026). */
export function clientIp(request, ip) {
  return String(ip || request.headers.get('x-nf-client-connection-ip') || 'unknown').trim().slice(0, 64);
}

export async function handleIntake(request, store, { now = Date.now(), limiter = shared, timeoutMs = 8000, ip } = {}) {
  const t0 = Date.now();
  if (request.method !== 'POST') return json(405, { error: 'method' }, { allow: 'POST' });
  if (!(request.headers.get('content-type') || '').startsWith('multipart/form-data')) return json(415, { error: 'type' });
  if (Number(request.headers.get('content-length') || 0) > MAX_BYTES + 64 * 1024) {
    return json(413, { errors: { file: 'That file is over 5 MB. Export one month only.' } });
  }
  const wait = limiter(clientIp(request, ip), now);
  if (wait) return json(429, { error: 'Too many uploads from this network. Try again in an hour.' }, { 'retry-after': String(wait) });

  let f;
  try { f = await request.formData(); } catch { return json(400, { error: 'form' }); }
  if (f.get('leave_empty') || f.get('website')) return json(400, { error: 'form' }); // honeypot: people never see this field
  const fields = { company: f.get('company') || '', email: f.get('email') || '', consent: f.get('consent') || '' };
  const file = f.get('file');
  const errors = checkFields(fields, file);
  if (Object.keys(errors).length) return json(400, { errors });

  const text = await file.text();
  const bad = scanExport(text);
  if (bad) return json(422, { errors: { file: bad } });

  const row = {
    company: String(fields.company).trim(), email: String(fields.email).trim().toLowerCase(),
    filename: String(file.name).slice(0, 120), bytes: file.size, sha256: await sha256Hex(text), text,
    consent_at: new Date(now).toISOString(), delete_after: new Date(now + KEEP_DAYS * 864e5).toISOString(),
  };
  try {
    let timer;
    const id = await Promise.race([store.save(row),
      new Promise((_, no) => { timer = setTimeout(() => no(new Error('timeout')), timeoutMs); })]).finally(() => clearTimeout(timer));
    return json(202, { ok: true, id });
  } catch (err) {
    // one JSON line, no personal data: never the email, company or file
    console.error(JSON.stringify({ event: 'xray_intake_save_failed', reason: String((err && err.message) || err).slice(0, 80), ms: Date.now() - t0 }));
    return json(503, { error: 'We could not save your file just now. Nothing was kept. Please try again.' });
  }
}
