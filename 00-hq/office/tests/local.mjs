// The office page on this machine, for tests and pictures: the real Worker code over a throwaway SQLite file standing in for D1.
//   node 00-hq/office/tests/local.mjs [port] [seed.json]     (seed: [[sql, params], …]; prints the sign-in link instead of sending it)
import { DatabaseSync } from "node:sqlite";
import { readFileSync } from "node:fs";
import http from "node:http";
import { build } from "../build.mjs";

export function d1(db) {
  const prep = (sql, args = []) => ({ sql, args, bind: (...a) => prep(sql, a), first: async () => db.prepare(sql).get(...args) ?? null, all: async () => ({ results: db.prepare(sql).all(...args) }), run: async () => (db.prepare(sql).run(...args), { success: true }) });
  return { prepare: s => prep(s), batch: async list => { for (const s of list) await s.run(); } };
}
export function fresh(seed = []) {
  const db = new DatabaseSync(":memory:"); db.exec(readFileSync(new URL("../schema.sql", import.meta.url), "utf8"));
  for (const [sql, params] of seed) db.prepare(sql).run(...params);
  return db;
}
export const KEYS = { DOOR: "door-for-tests-only-123", BRAIN_KEY: "k".repeat(40), TELEGRAM_BOT_TOKEN: "t", CEO_CHAT_ID: "1", REPO: "Akhilkanigicharla/kalpa-labs" };

export async function serve(port, seed, telegram = t => console.log(t)) {
  build(); const { handle } = await import("../routes.js"), env = { ...KEYS, DB: d1(fresh(seed)) };
  const ask = async (url, o) => { if (url.startsWith("https://api.telegram.org/")) { telegram(JSON.parse(o.body).text); return new Response("{}"); } return fetch(url, o); };
  const server = http.createServer(async (q, s) => {
    const chunks = []; for await (const c of q) chunks.push(c);
    const r = await handle(new Request(`http://localhost:${port}${q.url}`, { method: q.method, headers: q.headers, body: chunks.length ? Buffer.concat(chunks) : undefined }), env, ask);
    const h = {}; r.headers.forEach((v, k) => { if (k !== "set-cookie") h[k] = v; }); if (r.headers.getSetCookie().length) h["set-cookie"] = r.headers.getSetCookie();
    delete h["strict-transport-security"]; s.writeHead(r.status, h); s.end(Buffer.from(await r.arrayBuffer()));
  });
  await new Promise(ok => server.listen(port, ok)); return { server, env };
}
if (process.argv[1] && process.argv[1].endsWith("local.mjs")) { const port = Number(process.argv[2] || 8787); await serve(port, process.argv[3] ? JSON.parse(readFileSync(process.argv[3], "utf8")) : []); console.log(`http://localhost:${port}/door/${KEYS.DOOR}`); }
