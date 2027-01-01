// node --no-warnings 00-hq/office/tests/test.mjs     Offline: sign-in, strangers, saving, the brain's proof rules.
import assert from "node:assert";
import { test } from "node:test";
import { build, questRows } from "../build.mjs";
import { d1, fresh, KEYS } from "./local.mjs";
build(); const { handle } = await import("../routes.js"), at = "https://office.test";

function office(web = {}) {
  const sent = [], db = fresh(), env = { ...KEYS, DB: d1(db) }; let jar = {};
  const ask = async (url, o) => { if (url.startsWith("https://api.telegram.org/")) { sent.push(JSON.parse(o.body)); return new Response("{}"); } return url in web ? new Response(web[url]) : new Response("", { status: 404 }); };
  const go = async (method, path, body, head = {}) => {
    const r = await handle(new Request(at + path, { method, body: body && JSON.stringify(body), headers: { cookie: Object.entries(jar).map(c => c.join("=")).join("; "), ...(method === "POST" ? { origin: at } : {}), ...head } }), env, ask);
    for (const c of r.headers.getSetCookie()) { const [, k, v] = /^([^=]+)=([^;]*)/.exec(c); v ? jar[k] = v : delete jar[k]; } return r; };
  const token = () => /open#([0-9a-f]{64})/.exec(sent.at(-1).text)[1], brain = (path, body) => go(body ? "POST" : "GET", path, body, { authorization: "Bearer " + KEYS.BRAIN_KEY });
  return { go, sent, db, env, brain, token, forget: () => { jar = {}; }, signIn: async () => { await go("GET", "/door/" + KEYS.DOOR); await go("POST", "/send"); return go("POST", "/enter", { token: token() }); } };
}

test("a stranger gets 404 everywhere and can't make Telegram ring", async () => {
  const o = office(); for (const p of ["/", "/ceo", "/game", "/api/data", "/api/game", "/door/wrong", "/brain/quests"]) assert.equal((await o.go("GET", p)).status, 404, p);
  assert.equal((await o.go("POST", "/send")).status, 404); assert.equal(o.sent.length, 0);
});
test("the link works once, the session opens both pages, and only hashes are stored", async () => {
  const o = office(); assert.equal((await o.signIn()).status, 200); for (const p of ["/ceo", "/game", "/api/data"]) assert.equal((await o.go("GET", p)).status, 200, p);
  assert.equal((await o.go("POST", "/enter", { token: o.token() })).status, 403); const t = JSON.stringify([o.db.prepare("SELECT * FROM office_links").all(), o.db.prepare("SELECT * FROM office_sessions").all()]); assert.ok(!t.includes(o.token()));
});
test("the typed code works; old links, wrong codes and floods don't", async () => {
  const o = office(); await o.go("GET", "/door/" + KEYS.DOOR); await o.go("POST", "/send"); await o.go("POST", "/send"); assert.equal(o.sent.length, 1, "one a minute");
  const code = /device: (\w{4} \w{4})/.exec(o.sent[0].text)[1]; for (let i = 0; i < 9; i++) assert.equal((await o.go("POST", "/enter", { code: "AAAA AAA" + (i % 8 + 2) })).status, 403);
  assert.equal((await o.go("POST", "/enter", { code: code.toLowerCase() })).status, 200);
  const old = office(); await old.go("GET", "/door/" + KEYS.DOOR); await old.go("POST", "/send"); old.db.prepare("UPDATE office_links SET made=made-601").run(); assert.equal((await old.go("POST", "/enter", { token: old.token() })).status, 403);
  const guess = office(); await guess.go("GET", "/door/" + KEYS.DOOR); await guess.go("POST", "/send"); for (let i = 0; i < 10; i++) await guess.go("POST", "/enter", { code: "BBBBBBBB" });
  assert.equal((await guess.go("POST", "/enter", { code: /device: (\w{4} \w{4})/.exec(guess.sent[0].text)[1] })).status, 403, "codes stop after ten wrong ones"); assert.equal((await guess.go("POST", "/enter", { token: guess.token() })).status, 200, "his link still works");
});
test("another site can't press buttons, sign-out ends every session, pages are locked down", async () => {
  const o = office(); await o.signIn(); assert.equal((await o.go("POST", "/api/status", { id: "b4a", s: "done" }, { origin: "https://evil.test" })).status, 404);
  const r = await o.go("GET", "/ceo"), c = r.headers.get("content-security-policy"); assert.match(c, /default-src 'none'/); assert.ok(!/script-src[^;]*unsafe/.test(c)); assert.equal(r.headers.get("x-robots-tag"), "noindex, nofollow"); assert.match(r.headers.get("cache-control"), /no-store/);
  await o.go("POST", "/signout", {}); assert.equal(o.db.prepare("SELECT COUNT(*) n FROM office_sessions").get().n, 0); assert.equal((await o.go("GET", "/api/data")).status, 401);
});
test("his tap is saved as his; unknown quests and states are refused", async () => {
  const o = office(); await o.signIn(); assert.equal((await o.go("POST", "/api/status", { id: "b4a", s: "done" })).status, 200);
  const g = await (await o.go("GET", "/api/game")).json(); assert.equal(g.status[0].data.by, "akhil"); assert.equal(g.quests.length, 87);
  for (const b of [{ id: "zz", s: "done" }, { id: "b4a", s: "won" }, {}]) assert.equal((await o.go("POST", "/api/status", b)).status, 400);
});
test("the brain sees only its own quests, nearest to money first", async () => {
  const o = office(), l = await (await o.brain("/brain/quests")).json(); assert.equal(l.length, 15); assert.equal(l[0].id, "b3b"); assert.ok(l.every(x => x.who === "brain"));
  assert.equal((await o.go("GET", "/brain/quests", null, { authorization: "Bearer nope" })).status, 404);
});
const pr = (n, title, merged = true) => ({ [`https://api.github.com/repos/${KEYS.REPO}/pulls/${n}`]: JSON.stringify({ merged, title, body: "", base: { ref: "main" } }) });
test("the brain wins a quest only with proof that opens and fits", async () => {
  const o = office({ ...pr(1, "Ledger tracker (quest b6g)"), ...pr(2, "Something else"), ...pr(3, "quest b6g", false) });
  const mark = async b => (await o.brain("/brain/mark", b)).status;
  assert.equal(await mark({ id: "b6g", s: "done" }), 422); assert.equal(await mark({ id: "b6g", s: "done", proof: { number: 2 } }), 422); assert.equal(await mark({ id: "b6g", s: "done", proof: { number: 3 } }), 422);
  assert.equal(await mark({ id: "b6g", s: "done", proof: { number: 1 } }), 200); assert.equal(await mark({ id: "b6g", s: "doing" }), 409);
  for (const id of ["b1g", "b7f", "L07", "b1h", "hq1"]) assert.equal(await mark({ id, s: "done", proof: { number: 1 } }), 403, id);
});
test("a quest that needs his approval waits for his tap, even with proof", async () => {
  const o = office(pr(5, "GATE kit, quest b3b")); const r = await (await o.brain("/brain/mark", { id: "b3b", s: "done", note: "Kit built", proof: { number: 5 } })).json(); assert.match(r.now, /tap/);
  await o.signIn(); const g = await (await o.go("GET", "/api/game")).json(); assert.equal(g.status.length, 0); assert.equal(g.ready[0].id, "b3b");
});
test("a file proof stays in its folder and must hold the words", async () => {
  const raw = `https://raw.githubusercontent.com/${KEYS.REPO}/main/`, o = office({ [raw + "06-finops/sample.md"]: "This is evidence, not certification." });
  const s = async proof => (await o.brain("/brain/mark", { id: "b6d", s: "done", proof })).status;
  assert.equal(await s({ path: "00-hq/x.md", words: "evidence, not certification" }), 422); assert.equal(await s({ path: "06-finops/../x.md", words: "evidence, not certification" }), 422); assert.equal(await s({ path: "06-finops/sample.md", words: "something not there" }), 422);
  assert.equal(await s({ path: "06-finops/sample.md", words: "evidence, not certification" }), 200);
});
test("every quest in the game has an owner, and every brain quest a proof rule", () => { for (const q of questRows()) if (q.data.who === "brain") assert.ok(q.data.proof.kind && q.data.order && q.data.top, q.id); });
