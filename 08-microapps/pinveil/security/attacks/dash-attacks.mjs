// PinVeil v2 attack script: owner dashboard (/dash/*) and webhooks (pen test 22 Dec 2026).
// node 08-microapps/pinveil/security/attacks/dash-attacks.mjs   (exit code 1 if any attack worked)
import { attack, report, call, makeEnv, freshIp, HOST, SECRET, _reset, webauthnStub, CSRF, jar, cookieHdr, credId, rp } from "./kit.mjs";
import { createHmac } from "node:crypto";
import { deriveKeys } from "../../../../00-hq/site/netlify/functions/_pinveil/common.mjs";
import { validWebhookUrl, deliver } from "../../../../00-hq/site/netlify/functions/_pinveil/webhooks.mjs";

const env0 = () => { _reset(); const e = makeEnv(); e.deps.webauthn = webauthnStub; return e; };
const dash = (env, j, method, path, opt = {}) =>
  call(env, method, "dash/" + path, { ...opt, headers: { ...(method === "GET" ? {} : CSRF), ...cookieHdr(j), ...(opt.headers || {}) } });
async function signUp(env, name = "Shop", id = credId()) {
  const j = {}, e = { ...env, ip: freshIp() };
  const o = await dash(e, j, "POST", "register/options", { body: { name } }); jar(o, j);
  const v = await dash(e, j, "POST", "register/verify", { body: { response: { id, challenge: o.data.challenge, origin: HOST, rpID: rp, uv: true } } }); jar(v, j);
  return { j, id, owner: v.data.owner };
}
async function project(env, j) { return (await dash(env, j, "POST", "projects", { body: { name: "P" } })).data; }

await attack("DASH1", "IDOR: owner B reads, renames, re-keys, sets origins / webhook on owner A's project", async () => {
  const env = env0(), a = await signUp(env), b = await signUp(env), pa = await project(env, a.j), bad = [];
  const tries = [["GET", `projects/${pa.id}`], ["PATCH", `projects/${pa.id}`, { name: "x" }], ["POST", `projects/${pa.id}/keys`, { mode: "test" }],
    ["POST", `projects/${pa.id}/keys/test/roll`, {}], ["DELETE", `projects/${pa.id}/keys/test`], ["PUT", `projects/${pa.id}/origins`, { origins: ["https://evil.com"] }],
    ["PUT", `projects/${pa.id}/webhook`, { mode: "test", url: "https://evil.com/h" }], ["POST", `projects/${pa.id}/webhook/test/test`, {}],
    ["GET", `projects/${pa.id}/usage`], ["GET", `projects/${pa.id}/events?mode=test`]];
  for (const [m, path, body] of tries) { const r = await dash(env, b.j, m, path, body ? { body } : {}); if (r.status !== 404) bad.push(`${m} ${path}=${r.status}`); }
  const list = await dash(env, b.j, "GET", "projects");
  if (list.data.data.length) bad.push("listed");
  return { ok: !bad.length, detail: bad.join(" ") };
});
await attack("DASH2", "CSRF: no header, wrong header value, cross-site Origin, Origin null, header but evil Origin", async () => {
  const env = env0(), a = await signUp(env), bad = [];
  for (const h of [{}, { "x-pinveil-csrf": "true" }, { "x-pinveil-csrf": "1", origin: "https://evil.com" }, { "x-pinveil-csrf": "1", origin: "null" }, { "x-pinveil-csrf": "1", origin: HOST + ".evil.com" }]) {
    const r = await call(env, "POST", "dash/projects", { headers: { ...cookieHdr(a.j), ...h }, body: { name: "csrf" } });
    if (r.status !== 403) bad.push(JSON.stringify(h) + "=" + r.status);
  }
  return { ok: !bad.length, detail: bad.join(" ") };
});
await attack("DASH3", "cookie tampering: longer expiry, another sid, unsigned, mac from another secret, old cookie after sign-out", async () => {
  const env = env0(), a = await signUp(env), raw = a.j["__Host-pv_dash"], [sid, exp] = raw.split("."), bad = [];
  const other = deriveKeys("another-secret-of-at-least-32-characters!!").cookie;
  const forge = (v, key) => v + "." + createHmac("sha256", key).update(v).digest("base64url");
  for (const c of [`${sid}.${Number(exp) + 9e8}.${raw.split(".")[2]}`, `${"A".repeat(32)}.${exp}.${raw.split(".")[2]}`, `${sid}.${exp}`, forge(`${sid}.${exp}`, other), raw + "x"]) {
    const r = await call(env, "GET", "dash/me", { headers: { cookie: "__Host-pv_dash=" + c } });
    if (r.status !== 401) bad.push(c.slice(0, 12) + "=" + r.status);
  }
  await dash(env, a.j, "POST", "logout");
  const after = await call(env, "GET", "dash/me", { headers: { cookie: "__Host-pv_dash=" + raw } });
  if (after.status !== 401) bad.push("after logout=" + after.status);
  return { ok: !bad.length, detail: bad.join(" ") };
});
await attack("DASH4", "session fixation: a cookie planted before sign-in is replaced, and attacker's own session can't adopt the victim", async () => {
  const env = env0(), att = await signUp(env, "Att"), vic = await signUp(env, "Vic");
  const j = { ...att.j };                                     // victim's browser carries the attacker's cookie
  const o = await dash(env, j, "POST", "login/options", { body: {} }); jar(o, j);
  const v = await dash(env, j, "POST", "login/verify", { body: { response: { id: vic.id, challenge: o.data.challenge, origin: HOST, rpID: rp, uv: true, counter: 1 } } }); jar(v, j);
  const me = await dash(env, j, "GET", "me"), attMe = await dash(env, att.j, "GET", "me");
  return { ok: me.data.name === "Vic" && attMe.data.name === "Att" && j["__Host-pv_dash"] !== att.j["__Host-pv_dash"] };
});
await attack("DASH5", "passkey phishing / replay: wrong origin or RP ID, reused challenge, counter not rising", async () => {
  const env = env0(), a = await signUp(env), bad = [];
  const login = async (over) => { const j = {}; const o = await dash(env, j, "POST", "login/options", { body: {} }); jar(o, j);
    return dash(env, j, "POST", "login/verify", { body: { response: { id: a.id, challenge: o.data.challenge, origin: HOST, rpID: rp, uv: true, counter: 5, ...over } } }); };
  for (const over of [{ origin: "https://kalpalabs-dpdns.org" }, { rpID: "evil.com" }, { uv: false }, { counter: 0 }]) { const r = await login(over); if (r.status !== 401) bad.push(JSON.stringify(over) + "=" + r.status); }
  const j = {}, o = await dash(env, j, "POST", "login/options", { body: {} }); jar(o, j);
  const resp = { id: a.id, challenge: o.data.challenge, origin: HOST, rpID: rp, uv: true, counter: 9 };
  const r1 = await dash(env, j, "POST", "login/verify", { body: { response: resp } }), r2 = await dash(env, j, "POST", "login/verify", { body: { response: { ...resp, counter: 10 } } });
  if (r1.status !== 200 || r2.status !== 400) bad.push(`replay ${r1.status}/${r2.status}`);
  return { ok: !bad.length, detail: bad.join(" ") };
});
await attack("DASH6", "a signed-in owner can't attach someone else's existing passkey to their account", async () => {
  const env = env0(), a = await signUp(env), b = await signUp(env);
  const o = await dash(env, a.j, "POST", "register/options", { body: {} }); jar(o, a.j);
  const r = await dash(env, a.j, "POST", "register/verify", { body: { response: { id: b.id, challenge: o.data.challenge, origin: HOST, rpID: rp, uv: true } } });
  return { ok: r.status === 409, detail: "status " + r.status };
});
await attack("DASH7", "keys are shown once; listings give only short hints; no secret in GET replies", async () => {
  const env = env0(), a = await signUp(env), p = await project(env, a.j);
  const k = (await dash(env, a.j, "POST", `projects/${p.id}/keys`, { body: { mode: "test" } })).data;
  const all = JSON.stringify([(await dash(env, a.j, "GET", "projects")).data, (await dash(env, a.j, "GET", `projects/${p.id}`)).data, (await dash(env, a.j, "GET", "me")).data]);
  const tail = k.secret_key.slice(15);
  return { ok: !all.includes(k.secret_key) && !all.includes(tail.slice(0, 12)) && !all.includes(k.publishable_key), detail: "" };
});
await attack("DASH8", "XSS-shaped project and business names are stored as text (control and bidi characters removed)", async () => {
  const env = env0(), a = await signUp(env, "<img src=x onerror=alert(1)>\u202e");
  const p = await dash(env, a.j, "POST", "projects", { body: { name: "</script><script>alert(1)</script>" } });
  return { ok: p.status === 201 && !/\u202e/.test(a.owner.name) };   // stored as-is; the dashboard writes it with textContent (static check)
});
await attack("DASH9", "dashboard replies are never cacheable and carry nosniff", async () => {
  const env = env0(), a = await signUp(env), r = await dash(env, a.j, "GET", "me");
  return r.headers.get("cache-control") === "no-store" && r.headers.get("x-content-type-options") === "nosniff";
});

// ---------- Webhook SSRF ----------
const PRIVATE = ["https://127.0.0.1/", "https://[::1]/", "https://10.1.2.3/", "https://169.254.169.254/latest/meta-data/", "https://[::ffff:127.0.0.1]/",
  "https://[::ffff:7f00:1]/", "https://[::ffff:10.0.0.1]/", "https://[::ffff:169.254.169.254]/", "https://[64:ff9b::a9fe:a9fe]/", "https://[64:ff9b::7f00:1]/",
  "https://[2002:7f00:1::]/", "https://[2002:a9fe:a9fe::]/", "https://[::127.0.0.1]/", "https://[fd00::1]/", "https://[fe80::1]/", "https://[fec0::1]/",
  "https://0x7f.1/", "https://2130706433/", "https://0177.0.0.1/", "https://localhost./", "https://localhost/", "https://x.localhost/", "http://example.com/",
  "https://user:pw@example.com/", "https://[2001:db8::1]/", "https://100.64.0.1/", "https://198.18.0.1/", "https://224.0.0.1/", "https://metadata.google.internal/"];
await attack("SSRF1", "webhook URL check refuses loopback, private, link-local, metadata, IPv4-mapped / NAT64 / 6to4 IPv6, odd IPv4 spellings", async () => {
  const bad = PRIVATE.filter((u) => validWebhookUrl(u));
  return { ok: !bad.length, detail: bad.join(" ") };
});
await attack("SSRF2", "DNS answers a private address at delivery: nothing is sent", async () => {
  const sent = [];
  const ctx = { fetch: async (u) => { sent.push(u); return new Response("", { status: 200 }); }, lookup: async () => [{ address: "::ffff:10.0.0.9", family: 6 }] };
  const r = await deliver(ctx, "https://hooks.example.com/x", "pv_hook_x", "{}", Date.now());
  return { ok: !r.ok && sent.length === 0, detail: "sent " + sent.length };
});
await attack("SSRF3", "DNS rebinding: public answer at the check, private at connect time: the real sender refuses to connect", async () => {
  let n = 0;
  const lookup = async (h, o) => { n++; const a = n === 1 ? "93.184.216.34" : "127.0.0.1"; return o && o.all ? [{ address: a, family: 4 }] : [{ address: a, family: 4 }]; };
  const net = await import("node:net"), hits = [];
  const srv = net.createServer((s) => { hits.push(1); s.destroy(); });
  await new Promise((r) => srv.listen(443, "127.0.0.1", r).on("error", () => r()));
  const r = await deliver({ lookup }, "https://rebind.example.com/x", "pv_hook_x", "{}", Date.now());   // no ctx.fetch: the production sender
  srv.close();
  return { ok: !r.ok && hits.length === 0 && n >= 2, detail: `lookups=${n} connections=${hits.length}` };
});
await attack("SSRF4", "webhook test button: a private URL can't be saved, so the status oracle can't probe inside networks", async () => {
  const env = env0(), a = await signUp(env), p = await project(env, a.j), bad = [];
  for (const url of ["https://[::ffff:a9fe:a9fe]/", "https://127.0.0.1/", "https://[64:ff9b::a00:1]/"]) {
    const r = await dash(env, a.j, "PUT", `projects/${p.id}/webhook`, { body: { mode: "test", url } });
    if (r.status !== 400) bad.push(url + "=" + r.status);
  }
  return { ok: !bad.length, detail: bad.join(" ") };
});

report("PinVeil v2 dashboard + webhook attacks");
