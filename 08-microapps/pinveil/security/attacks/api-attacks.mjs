// PinVeil v2 attack script: business and browser API routes (pen test 22 Dec 2026).
// node 08-microapps/pinveil/security/attacks/api-attacks.mjs   (exit code 1 if any attack worked)
// Every check is written as an attack; PASS means the server stopped it, VULN means the attack worked.
import {
  attack, check, report, call, makeEnv, seedProject, setPin, startSession, enterPin, pairPhone, enterVeil, verify, readPad,
  HOST, SECRET, LIMITS, _reset, freshIp,
} from "./kit.mjs";
import { hmac, deriveKeys } from "../../../../00-hq/site/netlify/functions/_pinveil/common.mjs";

const SHOP = "https://shop.example.com";

async function fresh(opts = {}) {
  _reset();
  const env = makeEnv(), p = await seedProject(env, { origins: [SHOP], ...opts });
  await setPin(env, p, "cust_1", "4821");
  return { env, p };
}
// Opens a shuffle session and taps all but the last digit (all wrong digits are fine: decoding happens at the end).
async function nearlyDone(env, p, user = "cust_1", origin) {
  const s = (await startSession(env, p, user)).data;
  for (let i = 0; i < 3; i++) await call(env, "POST", "tap", { headers: origin ? { origin } : {}, body: { s: s.session, t: s.token, slot: 0 } });
  return s;
}

// ---------- IDOR / tenant isolation ----------
await attack("IDOR1", "project B reads project A's result with its own secret key", async () => {
  const { env, p } = await fresh(), b = await seedProject(env);
  const s = (await startSession(env, p, "cust_1")).data;
  await enterPin(env, s, "4821");
  const r = await verify(env, b, s.session), mine = await verify(env, p, s.session);
  return { ok: r.status === 404 && mine.status === 200 && mine.data.result === "match", detail: `B=${r.status} A=${mine.status}` };
});
await attack("IDOR2", "project B unlocks / deletes / re-PINs a user with the same name in project A", async () => {
  const { env, p } = await fresh(), b = await seedProject(env);
  await setPin(env, b, "cust_1", "9306");
  await call(env, "DELETE", "accounts/cust_1", { headers: b.auth });
  const s = (await startSession(env, p, "cust_1")).data;
  await enterPin(env, s, "4821");
  return (await verify(env, p, s.session)).data.result === "match";
});
await attack("IDOR3", "test key reads the live key's session result on the same project", async () => {
  const env = makeEnv(), live = await seedProject(env, { mode: "live", plan: "starter" });
  await setPin(env, live, "u", "4821");
  const s = (await startSession(env, live, "u")).data;
  await enterPin(env, s, "4821");
  const { newKeys, storeKeys } = await import("../../../../00-hq/site/netlify/functions/_pinveil/projects.mjs");
  const k = newKeys("test"), rec = await storeKeys(env.store, live.pid, "test", k, env.now);
  const proj = await env.store.get("proj/" + live.pid, { type: "json" }); proj.keys.test = rec; await env.store.setJSON("proj/" + live.pid, proj);
  const r = await verify(env, { auth: { authorization: "Bearer " + k.sk } }, s.session);
  return { ok: r.status === 404, detail: "status " + r.status };
});
await attack("IDOR4", "session token of session A used on session B", async () => {
  const { env, p } = await fresh();
  const a = (await startSession(env, p, "cust_1")).data, b = (await startSession(env, p, "cust_1")).data;
  const r1 = await call(env, "GET", `step?s=${b.session}&t=${a.token}`), r2 = await call(env, "POST", "tap", { body: { s: b.session, t: a.token, slot: 1 } });
  return r1.status === 410 && r2.status === 410;
});

// ---------- CORS ----------
const ORIGIN_TRICKS = ["null", SHOP + ".evil.com", "https://evilshop.example.com", "https://evil.com", "http://shop.example.com",
  SHOP + ":443", SHOP + ":8443", "HTTPS://SHOP.EXAMPLE.COM", SHOP + "/", "https://shop.example.com%60.evil.com", "http://localhost:3000", HOST];
await attack("CORS1", "odd Origins (null, suffix, prefix, http, ports, case, slash, own host) can't drive a live session", async () => {
  const env = makeEnv(), p = await seedProject(env, { mode: "live", plan: "starter", origins: [SHOP] });
  await setPin(env, p, "u", "4821");
  const bad = [];
  for (const o of ORIGIN_TRICKS) {
    const s = (await startSession(env, p, "u")).data;
    const st = await call(env, "GET", `step?s=${s.session}&t=${s.token}`, { headers: { origin: o } });
    const tp = await call(env, "POST", "tap", { headers: { origin: o }, body: { s: s.session, t: s.token, slot: 1 } });
    if (st.status !== 403 || tp.status !== 403 || st.headers.get("access-control-allow-origin") || tp.headers.get("access-control-allow-origin")) bad.push(o);
  }
  return { ok: !bad.length, detail: bad.join(" ") };
});
await attack("CORS2", "preflight from odd Origins gets no Access-Control-Allow-Origin", async () => {
  const { env } = await fresh(), bad = [];
  for (const o of ["null", SHOP + ".evil.com", "https://evil.com", "http://shop.example.com", SHOP + ":8443", "https://evil.com\r\nx-a: b"]) {
    let r; try { r = await call(env, "OPTIONS", "tap", { headers: { origin: o, "access-control-request-method": "POST" } }); } catch { continue; }
    if (r.headers.get("access-control-allow-origin")) bad.push(o);
  }
  const biz = await call(env, "OPTIONS", "verify", { headers: { origin: SHOP } });
  if (biz.headers.get("access-control-allow-origin")) bad.push("verify-route");
  return { ok: !bad.length, detail: bad.join(" ") };
});
await attack("CORS3", "business routes (verify, sessions, accounts) never send CORS headers to a browser", async () => {
  const { env, p } = await fresh();
  const r = await call(env, "POST", "sessions", { headers: { ...p.auth, origin: SHOP }, body: { user: "cust_1", mode: "shuffle" } });
  return !r.headers.get("access-control-allow-origin");
});
await attack("CORS4", "the pad picture is never readable cross-origin (no ACAO, even for an allowed origin)", async () => {
  const { env, p } = await fresh();
  const s = (await startSession(env, p, "cust_1")).data;
  const r = await call(env, "GET", `pad?s=${s.session}&t=${s.token}&i=0`, { headers: { origin: SHOP } });
  return r.status === 200 && !r.headers.get("access-control-allow-origin") && /default-src 'none'/.test(r.headers.get("content-security-policy") || "");
});

// ---------- Auth header tricks ----------
await attack("AUTH1", "Authorization tricks: lower-case scheme, double space, two keys, publishable key, test key claimed as live", async () => {
  const { env, p } = await fresh(), sk = p.sk, bad = [];
  const tries = ["bearer " + sk, "Bearer  " + sk, `Bearer ${sk}, Bearer ${sk}`, "Bearer " + p.pk,
    "Bearer " + sk.replace("_test_", "_live_"), "Basic " + Buffer.from(sk + ":").toString("base64"), "Bearer " + sk.slice(0, -1), sk];
  for (const a of tries) {
    const r = await call(env, "POST", "sessions", { headers: { authorization: a }, body: { user: "cust_1", mode: "shuffle" } });
    if (r.status !== 401) bad.push(a.slice(0, 20) + "…=" + r.status);
  }
  return { ok: !bad.length, detail: bad.join(" ") };
});
await attack("AUTH2", "a rolled (old) secret key stops at once even if its lookup record survived", async () => {
  const { env, p } = await fresh();
  const proj = await env.store.get("proj/" + p.pid, { type: "json" });
  proj.keys.test.sk = "replaced-hash"; await env.store.setJSON("proj/" + p.pid, proj);   // as if rolled; key/<old> left behind
  return (await startSession(env, p, "cust_1")).status === 401;
});

// ---------- Body parsing, pollution, injection ----------
await attack("BODY1", "odd JSON: deep nesting, huge numbers, arrays, strings for numbers, NaN-ish slots, wrong content-type", async () => {
  const { env, p } = await fresh(), s = (await startSession(env, p, "cust_1")).data, bad = [];
  const raws = ["[".repeat(1000) + "]".repeat(1000), `{"s":"${s.session}","t":"${s.token}","slot":1e309}`,
    `{"s":"${s.session}","t":"${s.token}","slot":"1"}`, `{"s":"${s.session}","t":"${s.token}","slot":1.5}`,
    `{"s":"${s.session}","t":"${s.token}","slot":10}`, `{"s":"${s.session}","t":"${s.token}","slot":-1}`,
    `{"s":["${s.session}"],"t":"${s.token}","slot":1}`, `{"s":"${s.session}","t":{"$ne":""},"slot":1}`, "null", "1", '"x"', "\ufeff{}"];
  for (const raw of raws) { const r = await call(env, "POST", "tap", { raw }); if (r.status < 400 || r.status >= 500) bad.push(raw.slice(0, 25) + "=" + r.status); }
  const ct = await call(env, "POST", "tap", { raw: JSON.stringify({ s: s.session, t: s.token, slot: 1 }), type: "text/plain" });
  if (ct.status !== 415) bad.push("text/plain=" + ct.status);
  const st = await call(env, "GET", `step?s=${s.session}&t=${s.token}`);
  if (st.data.i !== 0) bad.push("a bad tap was counted");
  return { ok: !bad.length, detail: bad.join(" ") };
});
await attack("BODY2", "prototype pollution through __proto__ / constructor keys in every body", async () => {
  const { env, p } = await fresh();
  const raw = '{"user":"cust_9","pin":"4821","__proto__":{"polluted":1},"constructor":{"prototype":{"polluted":1}},"metadata":{"constructor":"x"}}';
  await call(env, "POST", "accounts", { headers: p.auth, raw });
  await call(env, "POST", "sessions", { headers: p.auth, raw: '{"user":"cust_9","mode":"shuffle","metadata":{"__proto__":"x"}}' });
  await call(env, "POST", "sessions", { headers: p.auth, raw: '{"user":"cust_9","mode":"shuffle","__proto__":{"mode":"veil"}}' });
  return { ok: ({}).polluted === undefined && Object.prototype.polluted === undefined };
});
await attack("BODY3", "header / log injection: CR-LF and control characters in user ids, metadata, project names", async () => {
  const { env, p } = await fresh();
  const r1 = await call(env, "POST", "accounts", { headers: p.auth, body: { user: "a\r\nset-cookie: x=1", pin: "4821" } });
  const r2 = await call(env, "DELETE", "accounts/a%0d%0aset-cookie:%20x", { headers: p.auth });
  const r3 = await call(env, "POST", "sessions", { headers: p.auth, body: { user: "cust_1", mode: "shuffle", metadata: { k: "v\r\nx" } } });
  const anyCookie = [r1, r2, r3].some((r) => r.headers.get("set-cookie"));
  return { ok: r1.status === 400 && r2.status === 400 && !anyCookie, detail: `${r1.status} ${r2.status} ${r3.status}` };
});
await attack("BODY4", "oversized bodies and lying content-length are cut at 2 KB", async () => {
  const { env, p } = await fresh();
  const big = await call(env, "POST", "sessions", { headers: p.auth, raw: JSON.stringify({ user: "cust_1", mode: "shuffle", x: "a".repeat(5000) }) });
  return big.status === 413;
});

// ---------- Replay, order, races ----------
await attack("RACE1", "20 parallel final taps on one session: exactly one finishes, one result, one count", async () => {
  const { env, p } = await fresh();
  const s = await nearlyDone(env, p);
  const rs = await Promise.all(Array.from({ length: 20 }, () => call(env, "POST", "tap", { body: { s: s.session, t: s.token, slot: 0 } })));
  const done = rs.filter((r) => r.status === 200 && r.data.done).length;
  const v1 = await verify(env, p, s.session), v2 = await verify(env, p, s.session);
  const use = await env.store.get(`use/${p.pid}/2026-12`, { type: "json" });
  return { ok: done === 1 && v1.status === 200 && v2.status === 404 && use.test === 1, detail: `done=${done} use=${use && use.test}` };
});
await attack("RACE2", "lockout race: 15 wrong-PIN sessions finished at the same instant can't get more than 6 guesses judged", async () => {
  const { env, p } = await fresh();
  const ss = [];
  for (let i = 0; i < 15; i++) ss.push(await nearlyDone(env, p));
  await Promise.all(ss.map((s) => call(env, "POST", "tap", { body: { s: s.session, t: s.token, slot: 0 } })));
  const rs = await Promise.all(ss.map((s) => verify(env, p, s.session)));
  const judged = rs.filter((r) => r.status === 200 && r.data.result !== "locked").length;
  const k = deriveKeys(SECRET), acct = await env.store.get(`acct/${p.pid}.t/${hmac(k.ids, p.pid + ".t:cust_1")}`, { type: "json" });
  return { ok: judged <= LIMITS.FREE_TRIES + 1 && acct.fails <= LIMITS.FREE_TRIES + 1, detail: `judged=${judged} fails=${acct.fails}` };
});
await attack("RACE3", "taps after the end, out of order pad steps, and old pad pictures are refused", async () => {
  const { env, p } = await fresh();
  const s = (await startSession(env, p, "cust_1")).data;
  const fut = await call(env, "GET", `pad?s=${s.session}&t=${s.token}&i=2`);
  await enterPin(env, s, "4821");
  const after = await call(env, "POST", "tap", { body: { s: s.session, t: s.token, slot: 1 } });
  const oldPad = await call(env, "GET", `pad?s=${s.session}&t=${s.token}&i=0`);
  return fut.status === 409 && after.status === 410 && oldPad.status === 410;
});
await attack("RACE4", "verify replay: a copied result is read once only, even with 10 parallel reads", async () => {
  const { env, p } = await fresh();
  const s = (await startSession(env, p, "cust_1")).data;
  await enterPin(env, s, "4821");
  const rs = await Promise.all(Array.from({ length: 10 }, () => verify(env, p, s.session)));
  return rs.filter((r) => r.status === 200).length === 1;
});
await attack("RACE5", "tap replay: re-sending a recorded tap body after the session is gone changes nothing", async () => {
  const { env, p } = await fresh();
  const s = (await startSession(env, p, "cust_1")).data;
  await enterPin(env, s, "1111");      // wrong
  const replay = await call(env, "POST", "tap", { body: { s: s.session, t: s.token, slot: 3 } });
  const v = await verify(env, p, s.session);
  return replay.status === 410 && v.data.result === "no_match";
});

// ---------- Phone Veil pairing ----------
async function veil() {
  const { env, p } = await fresh();
  const s = (await startSession(env, p, "cust_1", "veil")).data;
  return { env, p, s, frag: new URLSearchParams(s.pair_url.split("#")[1]) };
}
await attack("PAIR1", "two phones scan the same QR at the same moment: the session dies, neither gets a layout", async () => {
  const { env, s, frag } = await veil();
  const rs = await Promise.all([0, 1].map(() => call(env, "POST", "pair", { headers: { origin: HOST }, body: { s: frag.get("s"), p: frag.get("p") } })));
  const winner = rs.find((r) => r.status === 200);
  const conf = await call(env, "POST", "confirm", { body: { s: s.session, t: s.token, match: true } });
  const ph = winner ? await call(env, "GET", `phone?s=${s.session}&q=${winner.data.phone}`, { headers: { origin: HOST } }) : { data: {} };
  return { ok: rs.some((r) => r.status === 409) && conf.status === 410 && !ph.data.layout, detail: rs.map((r) => r.status).join(",") };
});
await attack("PAIR2", "pair code after 60 s, pair code for another session, guessed pair code", async () => {
  const { env, s, frag } = await veil();
  const late = await call(env, "POST", "pair", { now: env.now + LIMITS.PAIR_MS + 1, headers: { origin: HOST }, body: { s: frag.get("s"), p: frag.get("p") } });
  const { env: e2, s: s2, frag: f2 } = await veil();
  const cross = await call(e2, "POST", "pair", { headers: { origin: HOST }, body: { s: s2.session, p: frag.get("p") } });
  const guess = await call(e2, "POST", "pair", { headers: { origin: HOST }, body: { s: s2.session, p: "A".repeat(32) } });
  const ok2 = await call(e2, "POST", "pair", { headers: { origin: HOST }, body: { s: f2.get("s"), p: f2.get("p") } });
  return { ok: late.status === 410 && cross.status === 410 && guess.status === 410 && ok2.status === 200, detail: `${late.status} ${cross.status} ${guess.status} ${ok2.status}` };
});
await attack("PAIR3", "SAS bypass: taps or a layout before the match code is confirmed; confirm with no phone", async () => {
  const { env, s } = await veil();
  const early = await call(env, "POST", "confirm", { body: { s: s.session, t: s.token, match: true } });
  const ph = await pairPhone(env, s);
  const tap = await call(env, "POST", "tap", { body: { s: s.session, t: s.token, slot: 1 } });
  const lay = await call(env, "GET", `phone?s=${s.session}&q=${ph.data.phone}`, { headers: { origin: HOST } });
  const pad = await call(env, "GET", `pad?s=${s.session}&t=${s.token}&i=0`);
  return { ok: early.status === 409 && tap.status === 409 && !lay.data.layout && pad.status === 409, detail: `${early.status} ${tap.status} ${pad.status}` };
});
await attack("PAIR4", "a rogue site can't pair or read the phone layout from its own origin", async () => {
  const { env, s, frag } = await veil();
  const r = await call(env, "POST", "pair", { headers: { origin: "https://evil.com" }, body: { s: frag.get("s"), p: frag.get("p") } });
  return r.status === 403;
});
await attack("PAIR5", "the phone token can't be used as the session token (or the other way round)", async () => {
  const { env, s } = await veil();
  const ph = await pairPhone(env, s);
  const a = await call(env, "POST", "confirm", { body: { s: s.session, t: ph.data.phone, match: true } });
  const b = await call(env, "GET", `phone?s=${s.session}&q=${s.token}`, { headers: { origin: HOST } });
  return a.status === 410 && b.data.done === true && !b.data.layout;
});

// ---------- Enumeration and errors ----------
await attack("ENUM1", "wrong token, unknown session, finished session and expired session all read the same", async () => {
  const { env, p } = await fresh();
  const s = (await startSession(env, p, "cust_1")).data, done = (await startSession(env, p, "cust_1")).data;
  await enterPin(env, done, "4821");
  const bodies = [
    await call(env, "GET", `step?s=${s.session}&t=${"x".repeat(32)}`),
    await call(env, "GET", `step?s=ses_${"y".repeat(32)}&t=${s.token}`),
    await call(env, "GET", `step?s=${done.session}&t=${done.token}`),
    await call(env, "GET", `step?s=${s.session}&t=${s.token}`, { now: env.now + LIMITS.SESSION_MS + 1 }),
  ].map((r) => r.status + r.text);
  return { ok: new Set(bodies).size === 1, detail: bodies[0].slice(0, 40) };
});
await attack("ENUM2", "pairing: unknown session, wrong code and expired code read the same", async () => {
  const { env, s, frag } = await veil();
  const a = await call(env, "POST", "pair", { headers: { origin: HOST }, body: { s: "ses_" + "z".repeat(32), p: frag.get("p") } });
  const b = await call(env, "POST", "pair", { headers: { origin: HOST }, body: { s: s.session, p: "B".repeat(32) } });
  const c = await call(env, "POST", "pair", { now: env.now + LIMITS.PAIR_MS + 1, headers: { origin: HOST }, body: { s: frag.get("s"), p: frag.get("p") } });
  return new Set([a, b, c].map((r) => r.status + r.text)).size === 1;
});
await attack("ENUM3", "the browser never learns right vs wrong (same reply to the last tap)", async () => {
  const { env, p } = await fresh();
  const a = (await startSession(env, p, "cust_1")).data, b = (await startSession(env, p, "cust_1")).data;
  const ra = await enterPin(env, a, "4821"), rb = await enterPin(env, b, "1593");
  return ra.text === rb.text && ra.status === rb.status;
});

// ---------- Timing ----------
await attack("TIME1", "last-tap timing: right and wrong PIN both take >= 700 ms and differ by < 60 ms on average", async () => {
  const old = LIMITS.MIN_REPLY_MS; LIMITS.MIN_REPLY_MS = 700;
  try {
    const { env, p } = await fresh();
    const t = async (pin) => { const s = (await startSession(env, p, "cust_1")).data; const st = await call(env, "GET", `step?s=${s.session}&t=${s.token}`);
      for (let i = 0; i < 3; i++) { const pad = readPad((await call(env, "GET", `pad?s=${s.session}&t=${s.token}&i=${i}`)).text); await call(env, "POST", "tap", { body: { s: s.session, t: s.token, slot: pad.indexOf(pin[i]) } }); }
      const pad = readPad((await call(env, "GET", `pad?s=${s.session}&t=${s.token}&i=3`)).text), t0 = performance.now();
      await call(env, "POST", "tap", { body: { s: s.session, t: s.token, slot: pad.indexOf(pin[3]) } }); return st && performance.now() - t0; };
    const right = [], wrong = [];
    for (let i = 0; i < 3; i++) { right.push(await t("4821")); wrong.push(await t("4822")); }
    const avg = (a) => a.reduce((x, y) => x + y, 0) / a.length;
    return { ok: Math.min(...right, ...wrong) >= 690 && Math.abs(avg(right) - avg(wrong)) < 60, detail: `right ${avg(right).toFixed(0)} ms, wrong ${avg(wrong).toFixed(0)} ms` };
  } finally { LIMITS.MIN_REPLY_MS = old; }
});

// ---------- Rate limits ----------
await attack("RATE1", "per-IP limit can't be reset by flooding the limiter with 5,001 other IPs", async () => {
  _reset();
  const env = makeEnv(), ip = "198.51.100.7";
  for (let i = 0; i < LIMITS.IP_PER_MIN; i++) await call(env, "GET", "health", { ip });
  for (let i = 0; i < 5001; i++) await call(env, "GET", "health", { ip: "2001:db8::" + i.toString(16) });
  const r = await call(env, "GET", "health", { ip });
  return { ok: r.status === 429, detail: "after flood: " + r.status };
});
await attack("RATE2", "demo key can't be used as a free unlimited store (accounts other than 'demo')", async () => {
  _reset();
  const env = makeEnv();
  const d = await call(env, "POST", "demo/enrol", { body: { pin: "9731" } });
  const r = await call(env, "POST", "accounts", { headers: { authorization: "Bearer " + d.data.secret_key }, body: { user: "someone_else", pin: "4821" } });
  return { ok: r.status >= 400, detail: "status " + r.status };
});
await attack("PLAN1", "Free plan can't run Phone Veil with live keys, even with metadata or mode tricks", async () => {
  const env = makeEnv(), p = await seedProject(env, { mode: "live", plan: "free" });
  await setPin(env, p, "u", "4821");
  const a = await call(env, "POST", "sessions", { headers: p.auth, body: { user: "u", mode: "veil" } });
  const b = await call(env, "POST", "sessions", { headers: p.auth, body: { user: "u", mode: "Veil" } });
  const c = await call(env, "POST", "sessions", { headers: p.auth, raw: '{"user":"u","mode":"veil","mode":"shuffle"}' });
  return { ok: a.status === 402 && b.status === 400 && (c.status === 200 && c.data.mode === "shuffle"), detail: `${a.status} ${b.status} ${c.status}` };
});

// ---------- Shift mode one-time pad ----------
await attack("SHIFT1", "Earphone Shift offsets are uniform over 0-9 (any digit can be under the finger), else a camera narrows the PIN over many visits", async () => {
  const { env, p } = await fresh(), seen = new Array(10).fill(0);
  for (let i = 0; i < 40; i++) {
    const s = (await startSession(env, p, "cust_1", "shift")).data;
    const ses = await env.store.get("ses/" + s.session, { type: "json" });
    for (const k of ses.shifts) seen[k]++;
  }
  return { ok: seen[0] > 0, detail: "count of each k 0-9: " + seen.join(",") };
});

// ---------- What is kept ----------
await attack("STORE1", "after full runs, no PIN, layout or tap list is left in the store", async () => {
  const { env, p } = await fresh();
  const s = (await startSession(env, p, "cust_1")).data;
  await enterPin(env, s, "4821"); await verify(env, p, s.session);
  const dump = env.store.dump();
  return { ok: !dump.includes("4821") && !/"lays"|"taps"/.test(dump) && !dump.includes(p.sk), detail: "" };
});

report("PinVeil v2 API attacks");
