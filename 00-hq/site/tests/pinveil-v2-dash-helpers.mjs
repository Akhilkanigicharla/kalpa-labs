// Dashboard test helpers: a fake passkey library and authenticator, a cookie jar, and sign-up / new-project shortcuts.
import assert from "node:assert/strict";
import { HOST, call, makeEnv, freshIp } from "./pinveil-v2-helpers.mjs";

// --- Fake authenticator + library stub ---------------------------------------------------------------------------
export const pub = (id) => Buffer.from("pub:" + id);
let chalN = 0;
export const stub = {
  async generateRegistrationOptions(o) { return { challenge: "regchal" + (++chalN), rp: { id: o.rpID, name: o.rpName }, user: { name: o.userName }, excludeCredentials: o.excludeCredentials }; },
  async verifyRegistrationResponse({ response: r, expectedChallenge, expectedOrigin, expectedRPID, requireUserVerification }) {
    const ok = r && r.challenge === expectedChallenge && r.origin === expectedOrigin && r.rpID === expectedRPID && (r.uv || !requireUserVerification);
    return ok ? { verified: true, registrationInfo: { credential: { id: r.id, publicKey: new Uint8Array(pub(r.id)), counter: 0, transports: ["internal"] } } } : { verified: false };
  },
  async generateAuthenticationOptions(o) { return { challenge: "authchal" + (++chalN), rpId: o.rpID, userVerification: o.userVerification }; },
  async verifyAuthenticationResponse({ response: r, expectedChallenge, expectedOrigin, expectedRPID, requireUserVerification, credential }) {
    const ok = r.challenge === expectedChallenge && r.origin === expectedOrigin && r.rpID === expectedRPID && (r.uv || !requireUserVerification) &&
      r.id === credential.id && r.sig === "signed-by:" + Buffer.from(credential.publicKey).toString() && r.counter > credential.counter;
    if (!ok) throw new Error("Signature did not verify");
    return { verified: true, authenticationInfo: { newCounter: r.counter } };
  },
};
export const authenticator = (id) => ({
  register: (challenge, over = {}) => ({ id, challenge, origin: HOST, rpID: new URL(HOST).hostname, uv: true, ...over }),
  sign: (challenge, counter, over = {}) => ({ id, challenge, origin: HOST, rpID: new URL(HOST).hostname, uv: true, counter, sig: "signed-by:" + pub(id).toString(), ...over }),
});
export const credId = () => "cred" + Math.random().toString(36).slice(2).padEnd(14, "x") + "AAAA";

// --- Cookie jar helpers ------------------------------------------------------------------------------------------
export const CSRF = { "x-pinveil-csrf": "1" };
export function jar(res, into = {}) {
  for (const line of res.headers.getSetCookie()) { const [nv] = line.split(";"); const i = nv.indexOf("="); into[nv.slice(0, i)] = nv.slice(i + 1); }
  for (const k of Object.keys(into)) if (!into[k]) delete into[k];
  return into;
}
export const cookieHdr = (j) => ({ cookie: Object.entries(j).map(([k, v]) => `${k}=${v}`).join("; ") });
export const env0 = () => { const e = makeEnv(); e.deps.webauthn = stub; return e; };
export const dash = (env, j, method, path, opt = {}) =>
  call(env, method, "dash/" + path, { ...opt, headers: { ...(method === "GET" ? {} : CSRF), ...cookieHdr(j), ...(opt.headers || {}) } });

export async function signUp(env, name = "Asha's Café", id = credId()) {
  const j = {}, ip = freshIp();
  const o = await dash({ ...env, ip }, j, "POST", "register/options", { body: { name } });
  assert.equal(o.status, 200, JSON.stringify(o.data)); jar(o, j);
  const v = await dash({ ...env, ip }, j, "POST", "register/verify", { body: { response: authenticator(id).register(o.data.challenge) } });
  assert.equal(v.status, 200, JSON.stringify(v.data)); jar(v, j);
  return { j, id, owner: v.data.owner };
}
export async function newProject(env, j, name = "Main shop") {
  const r = await dash(env, j, "POST", "projects", { body: { name } });
  assert.equal(r.status, 201, JSON.stringify(r.data));
  return r.data.id;
}

