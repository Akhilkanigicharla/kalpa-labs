// A134: Web Push with no npm package (Node crypto only). VAPID (RFC 8292) + aes128gcm payload encryption (RFC 8291 / RFC 8188).
// Env (set by Akhil in Netlify, never in code): VAPID_PUBLIC_KEY, VAPID_PRIVATE_KEY (base64url, from `node core/webpush.js keys`),
// VAPID_SUBJECT (mailto: address push services can write to about abuse).
// Only the big browser push services are allowed as endpoints, so a stored "subscription" can't make us call any other URL.
const crypto = require("crypto");

const b64u = (buf) => Buffer.from(buf).toString("base64url");
const unb64u = (s) => Buffer.from(String(s || ""), "base64url");
const PUSH_HOSTS = [/^fcm\.googleapis\.com$/, /^(updates\.)?push\.services\.mozilla\.com$/, /^[a-z0-9-]+\.notify\.windows\.com$/, /^web\.push\.apple\.com$/];

/** Is this a subscription we accept? https endpoint on a known push service, 65-byte P-256 key, 16-byte auth secret. */
function validSubscription(sub) {
  if (!sub || typeof sub !== "object" || typeof sub.endpoint !== "string" || sub.endpoint.length > 1000) return false;
  let u; try { u = new URL(sub.endpoint); } catch (e) { return false; }
  if (u.protocol !== "https:" || u.username || u.password || u.port || !PUSH_HOSTS.some((h) => h.test(u.hostname))) return false;
  const k = sub.keys || {}; const p = unb64u(k.p256dh), a = unb64u(k.auth);
  return p.length === 65 && p[0] === 4 && a.length === 16;
}

function vapidKeys() { // a fresh pair, printed once for Akhil to paste into Netlify env
  const e = crypto.createECDH("prime256v1"); e.generateKeys();
  return { publicKey: b64u(e.getPublicKey()), privateKey: b64u(e.getPrivateKey()) };
}

/** Authorization header value: "vapid t=<ES256 JWT>, k=<public key>". */
function vapidAuth(endpoint, { publicKey, privateKey, subject }, nowS = Math.floor(Date.now() / 1000)) {
  const pub = unb64u(publicKey);
  const key = crypto.createPrivateKey({ format: "jwk", key: { kty: "EC", crv: "P-256", d: privateKey, x: b64u(pub.subarray(1, 33)), y: b64u(pub.subarray(33, 65)) } });
  const head = b64u(JSON.stringify({ typ: "JWT", alg: "ES256" }));
  const body = b64u(JSON.stringify({ aud: new URL(endpoint).origin, exp: nowS + 12 * 3600, sub: subject }));
  const sig = crypto.sign("sha256", Buffer.from(head + "." + body), { key, dsaEncoding: "ieee-p1363" });
  return `vapid t=${head}.${body}.${b64u(sig)}, k=${publicKey}`;
}

const hmac = (key, data) => crypto.createHmac("sha256", key).update(data).digest();
/** RFC 8291 §3.4 + RFC 8188: one aes128gcm record. `salt` and `ephemeral` only passed in by tests. */
function encrypt(plaintext, sub, { salt = crypto.randomBytes(16), ephemeral } = {}) {
  const uaPub = unb64u(sub.keys.p256dh), auth = unb64u(sub.keys.auth);
  const e = crypto.createECDH("prime256v1");
  if (ephemeral) e.setPrivateKey(ephemeral); else e.generateKeys();
  const asPub = e.getPublicKey(), secret = e.computeSecret(uaPub);
  const ikm = hmac(hmac(auth, secret), Buffer.concat([Buffer.from("WebPush: info\0"), uaPub, asPub, Buffer.from([1])]));
  const prk = hmac(salt, ikm);
  const cek = hmac(prk, Buffer.from("Content-Encoding: aes128gcm\0\x01")).subarray(0, 16);
  const nonce = hmac(prk, Buffer.from("Content-Encoding: nonce\0\x01")).subarray(0, 12);
  const c = crypto.createCipheriv("aes-128-gcm", cek, nonce);
  const ct = Buffer.concat([c.update(Buffer.concat([Buffer.from(plaintext), Buffer.from([2])])), c.final(), c.getAuthTag()]);
  const rs = Buffer.alloc(4); rs.writeUInt32BE(4096);
  return Buffer.concat([salt, rs, Buffer.from([asPub.length]), asPub, ct]);
}

/** Send one push. Returns { ok, gone } — gone = the browser dropped the subscription (404/410), so delete it. */
async function send(sub, payload, vapid, { ttl = 3600, urgency = "high" } = {}) {
  if (!validSubscription(sub)) return { ok: false, gone: true };
  const body = encrypt(JSON.stringify(payload).slice(0, 3000), sub);
  try {
    const r = await fetch(sub.endpoint, { method: "POST", body, signal: AbortSignal.timeout(8000),
      headers: { Authorization: vapidAuth(sub.endpoint, vapid), "Content-Encoding": "aes128gcm", "Content-Type": "application/octet-stream", TTL: String(ttl), Urgency: urgency } });
    return { ok: r.status >= 200 && r.status < 300, gone: r.status === 404 || r.status === 410, status: r.status };
  } catch (e) { return { ok: false, gone: false, error: e.name }; }
}

function vapidFromEnv(env = process.env) {
  if (!env.VAPID_PUBLIC_KEY || !env.VAPID_PRIVATE_KEY) return null;
  return { publicKey: env.VAPID_PUBLIC_KEY, privateKey: env.VAPID_PRIVATE_KEY, subject: env.VAPID_SUBJECT || "mailto:aakhiil51458@gmail.com" };
}

module.exports = { validSubscription, vapidKeys, vapidAuth, encrypt, send, vapidFromEnv, b64u, unb64u };
if (require.main === module && process.argv[2] === "keys") console.log(JSON.stringify(vapidKeys(), null, 1));
