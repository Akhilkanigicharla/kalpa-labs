#!/usr/bin/env node
// Tab Lifeboat licence tool (Node 20+, no packages). The PRIVATE key stays with Akhil: a file outside the repo, or the
// GitHub secret TLB_LICENCE_PRIVATE_JWK for an Action that issues keys after a payment. It is never printed.
//   node tools/licence.mjs keygen <path-for-private-key>   writes the private key there (mode 600), prints the PUBLIC key
//                                                         line to set as WXT_LICENCE_PUBLIC_KEY when building the extension
//   node tools/licence.mjs sign --kind week|month|lifetime|year --id <order-id> [--key <private-key-file>]
//                                                         prints one licence key (or reads env TLB_LICENCE_PRIVATE_JWK)
import { webcrypto as wc } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";

const b64u = (b) => Buffer.from(b).toString("base64url");
const DAY = 864e5, LEN = { week: 7 * DAY, month: 31 * DAY, year: 366 * DAY, lifetime: null };

export async function keygen() {
  const kp = await wc.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]);
  const priv = await wc.subtle.exportKey("jwk", kp.privateKey), pub = await wc.subtle.exportKey("jwk", kp.publicKey);
  return { priv, publicLine: `${pub.x}.${pub.y}` };
}

export async function sign(privJwk, { kind, id, now = Date.now() }) {
  if (!(kind in LEN)) throw new Error("kind must be week, month, year or lifetime");
  if (!/^[A-Za-z0-9_-]{4,64}$/.test(id ?? "")) throw new Error("id must be 4-64 letters, digits, - or _ (the order or payment id)");
  const payload = { v: 1, id, kind, iat: now, exp: LEN[kind] === null ? null : now + LEN[kind] };
  const signed = `TLB1.${b64u(JSON.stringify(payload))}`;
  const k = await wc.subtle.importKey("jwk", privJwk, { name: "ECDSA", namedCurve: "P-256" }, false, ["sign"]);
  const sig = await wc.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, k, new TextEncoder().encode(signed));
  return `${signed}.${b64u(sig)}`;
}

const arg = (n) => { const i = process.argv.indexOf(`--${n}`); return i > 0 ? process.argv[i + 1] : undefined; };
if (import.meta.url === `file://${process.argv[1]}`) {
  const cmd = process.argv[2];
  if (cmd === "keygen") {
    const out = process.argv[3];
    if (!out) { console.error("Say where to save the private key, e.g. node tools/licence.mjs keygen ~/tab-lifeboat-licence.jwk"); process.exit(1); }
    if (existsSync(out)) { console.error(`${out} already exists; not overwriting a private key.`); process.exit(1); }
    const { priv, publicLine } = await keygen();
    writeFileSync(out, JSON.stringify(priv), { mode: 0o600 });
    console.error(`Private key saved to ${out}. Keep it secret and backed up; never commit it.`);
    console.log(publicLine);
  } else if (cmd === "sign") {
    const raw = process.env.TLB_LICENCE_PRIVATE_JWK || (arg("key") ? readFileSync(arg("key"), "utf8") : "");
    if (!raw) { console.error("Give the private key with --key <file> or env TLB_LICENCE_PRIVATE_JWK."); process.exit(1); }
    console.log(await sign(JSON.parse(raw), { kind: arg("kind"), id: arg("id") }));
  } else {
    console.error("Use: keygen <file> | sign --kind week|month|lifetime --id <order-id> [--key <file>]"); process.exit(1);
  }
}
