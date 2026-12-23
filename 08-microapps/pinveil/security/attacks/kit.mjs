// Shared kit for the PinVeil v2 attack scripts. Drives the REAL server handler (00-hq/site/netlify/functions/_pinveil)
// with the in-memory Blobs fake from 00-hq/site/tests/pinveil-v2-helpers.mjs. No network: webhook fetch and DNS are fakes.
// Run from the repo root after `cd 00-hq/site && npm ci --ignore-scripts` (the server's dependencies live there).
export * from "../../../../00-hq/site/tests/pinveil-v2-helpers.mjs";
export { _reset, LIMITS } from "../../../../00-hq/site/netlify/functions/_pinveil/v2.mjs";
import { HOST } from "../../../../00-hq/site/tests/pinveil-v2-helpers.mjs";

const results = [];
// Each check: expect a safe outcome. ok=true -> PASS (attack failed), ok=false -> VULN (attack worked).
export function check(id, name, ok, detail = "") {
  results.push({ id, name, ok: !!ok, detail });
}
export async function attack(id, name, fn) {
  try { const r = await fn(); check(id, name, r === true || (r && r.ok), r && r.detail); }
  catch (e) { check(id, name, false, "threw: " + (e && e.stack ? e.stack.split("\n").slice(0, 2).join(" ") : e)); }
}
export function report(title) {
  const bad = results.filter((r) => !r.ok);
  console.log(`\n== ${title}: ${results.length - bad.length}/${results.length} attacks blocked ==`);
  for (const r of results) console.log(`${r.ok ? "PASS" : "VULN"}  ${r.id.padEnd(6)} ${r.name}${r.detail ? "  [" + r.detail + "]" : ""}`);
  if (bad.length) process.exitCode = 1;
  return results;
}

// A fake WebAuthn library (same shape as the dashboard tests' stub): it checks challenge, origin, RP ID, UV and counter.
const pub = (id) => Buffer.from("pub:" + id);
let chalN = 0;
export const webauthnStub = {
  async generateRegistrationOptions(o) { return { challenge: "regchal" + (++chalN), rp: { id: o.rpID } }; },
  async verifyRegistrationResponse({ response: r, expectedChallenge, expectedOrigin, expectedRPID }) {
    const ok = r && r.challenge === expectedChallenge && r.origin === expectedOrigin && r.rpID === expectedRPID && r.uv;
    return ok ? { verified: true, registrationInfo: { credential: { id: r.id, publicKey: new Uint8Array(pub(r.id)), counter: 0, transports: [] } } } : { verified: false };
  },
  async generateAuthenticationOptions(o) { return { challenge: "authchal" + (++chalN), rpId: o.rpID }; },
  async verifyAuthenticationResponse({ response: r, expectedChallenge, expectedOrigin, expectedRPID, credential }) {
    const ok = r.challenge === expectedChallenge && r.origin === expectedOrigin && r.rpID === expectedRPID && r.uv && r.id === credential.id && r.counter > credential.counter;
    if (!ok) throw new Error("bad signature");
    return { verified: true, authenticationInfo: { newCounter: r.counter } };
  },
};
export const CSRF = { "x-pinveil-csrf": "1" };
export function jar(res, into = {}) {
  for (const line of res.headers.getSetCookie()) { const [nv] = line.split(";"); const i = nv.indexOf("="); into[nv.slice(0, i)] = nv.slice(i + 1); }
  for (const k of Object.keys(into)) if (!into[k]) delete into[k];
  return into;
}
export const cookieHdr = (j) => ({ cookie: Object.entries(j).map(([k, v]) => `${k}=${v}`).join("; ") });
export const credId = () => "cred" + Math.random().toString(36).slice(2).padEnd(14, "x") + "AAAA";
export const rp = new URL(HOST).hostname;
