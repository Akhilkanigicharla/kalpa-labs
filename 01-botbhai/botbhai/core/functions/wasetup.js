// WhatsApp setup check, one address to open: /.netlify/functions/wasetup
// It says which provider is switched on and what works on that route today. For 360dialog it also registers this
// site's webhook address with 360dialog, using the key that already sits in Netlify, so no key is ever typed into
// a command line or pasted into a chat. The answer never contains a key or the full webhook address.
// Safe to call again: it sets the same address each time. Limited to 4 calls a day, and it registers nothing until
// the database is set (the limit lives there, and the bot can't answer without it anyway).
const L = require("./_lib.js");
const WA = require("../waprovider.js");

const out = (status, body) => { const r = L.json(status, body, false); r.headers["Cache-Control"] = "no-store"; r.headers["X-Robots-Tag"] = "noindex"; return r; };
const originOf = (u) => { try { const o = new URL(u).origin; return /^https:/.test(o) ? o : ""; } catch (e) { return ""; } };

// The address to register is this deploy's own: the one the check was opened on, but only when Netlify itself
// names it for this site (the live address, or a test deploy "<id>--<site>.netlify.app"). Anything else falls
// back to the site's live address, so the check can never point the webhook at someone else's server.
function siteOrigin(event, env = process.env) {
  const known = [env.SITE_URL, env.URL, env.DEPLOY_PRIME_URL, env.DEPLOY_URL].map(originOf).filter(Boolean);
  const h = (event && event.headers) || {}; const host = String(h.host || h.Host || "").toLowerCase().slice(0, 120);
  const name = /^[a-z0-9-]+$/.test(env.SITE_NAME || "") ? env.SITE_NAME : "";
  if (host && known.includes(`https://${host}`)) return `https://${host}`;
  if (host && name && new RegExp(`^[a-z0-9-]+--${name}\\.netlify\\.app$`).test(host)) return `https://${host}`;
  return known[0] || "";
}

async function registerD360(event, env = process.env) {
  const site = siteOrigin(event, env);
  const key = WA.webhookKey(env);
  if (!env.D360_API_KEY) return "not set: D360_API_KEY is missing in Netlify";
  if (!key) return "not set: D360_WEBHOOK_KEY is shorter than 24 characters";
  if (!site) return "not set: the site address is unknown (SITE_URL)";
  const base = String(env.D360_BASE || "https://waba-v2.360dialog.io");
  const hook = `${site}/.netlify/functions/whatsapp`;
  // The test line gets the key on the address; a real number gets it as a header, which keeps it out of request logs.
  const body = WA.testLine(env) ? { url: `${hook}?k=${key}` } : { url: hook, headers: { Authorization: `Bearer ${key}` } };
  try {
    const res = await fetch(`${new URL(base).origin}/v1/configs/webhook`, { method: "POST", headers: { "D360-API-KEY": env.D360_API_KEY, "Content-Type": "application/json" }, body: JSON.stringify(body), signal: AbortSignal.timeout(10000) });
    return res.ok ? `registered for ${new URL(site).host}` : `failed: 360dialog answered ${res.status}`;
  } catch (e) { return "failed: 360dialog could not be reached"; }
}

exports.handler = async (event) => {
  if (event.httpMethod !== "GET") return out(405, { error: "method" });
  if (String(event.rawQuery || "").length > 200) return out(414, { error: "This address takes no extras." });
  const caps = WA.capabilities();
  const hasDb = !!(process.env.SUPABASE_URL && process.env.SUPABASE_SERVICE_ROLE_KEY);
  const database = hasDb ? "set" : "not set: SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY are missing, so the bot can't answer yet";
  let webhook;
  if (caps.provider === "d360") {
    if (!hasDb) webhook = "not set: waiting for the database settings";
    else if (!(await L.rateHit("wasetup", 86400, 4).catch(() => false))) return out(429, { error: "Too many checks today. Try tomorrow." });
    else webhook = await registerD360(event);
  } else if (caps.provider === "twilio") webhook = process.env.TWILIO_WEBHOOK_URL && process.env.TWILIO_AUTH_TOKEN ? "type the address from TWILIO_WEBHOOK_URL into Twilio's sender settings" : "not set: TWILIO_WEBHOOK_URL / TWILIO_AUTH_TOKEN are missing";
  else webhook = process.env.WA_VERIFY_TOKEN && process.env.WA_APP_SECRET ? "type this site's whatsapp function address into Meta's webhook settings" : "not set: WA_VERIFY_TOKEN / WA_APP_SECRET are missing";
  return out(200, Object.assign({ ok: hasDb && !/^(not set|failed)/.test(webhook) }, caps, { database, webhook }));
};
exports._registerD360 = registerD360; exports._siteOrigin = siteOrigin;
