import * as auth from "./auth.js";
import { json, gameJson, dataJson, put } from "./data.js";
import { questList, mark } from "./brain.js";
import { PAGES, QUESTS } from "./_assets.js";

const quests = JSON.parse(QUESTS), ids = new Set(quests.map(q => q.id));
const SAFE = { "cache-control": "private, no-store", "x-robots-tag": "noindex, nofollow", "referrer-policy": "no-referrer", "x-content-type-options": "nosniff", "x-frame-options": "DENY",
  "strict-transport-security": "max-age=31536000", "cross-origin-opener-policy": "same-origin", "permissions-policy": "camera=(), microphone=(), geolocation=()" };
const none = () => new Response("Not found", { status: 404 });
const page = (name, more) => { const p = PAGES[name]; return new Response(p.html, { headers: { "content-type": "text/html; charset=utf-8", "content-security-policy": p.csp, ...more } }); };
const to = where => new Response(null, { status: 302, headers: { location: where } });
const body = async req => { if (Number(req.headers.get("content-length") || 0) > 4000) return null; try { const t = await req.text(); return t.length > 4000 ? null : JSON.parse(t); } catch { return null; } };

async function route(req, env, ask) {
  const u = new URL(req.url), key = `${req.method} ${u.pathname}`;
  if (u.pathname.startsWith("/brain/")) {
    if (!auth.bearer(req, env.BRAIN_KEY)) return none();
    if (key === "GET /brain/quests") return json(JSON.stringify(await questList(env, quests)));
    if (key === "POST /brain/mark") { const r = await mark(env, quests, await body(req), ask); return json(JSON.stringify(r.body), r.status); }
    return none();
  }
  if (req.method === "GET" && env.DOOR && env.DOOR.length >= 16 && u.pathname === `/door/${env.DOOR}`) return new Response(null, { status: 302, headers: { location: "/", "set-cookie": auth.door() } });
  if (req.method === "POST" && req.headers.get("origin") !== u.origin) return none(); // another site can't press our buttons
  if (key === "GET /open") return page("open");
  if (key === "POST /enter") { const b = await body(req) || {}, c = await auth.open(env, { token: b.token, typed: b.code }); if (!c) return json('{"ok":false}', 403);
    const h = new Headers({ "content-type": "application/json" }); h.append("set-cookie", c); h.append("set-cookie", auth.door()); return new Response('{"ok":true}', { headers: h }); }
  const known = auth.knowsDoor(req);
  if (key === "POST /send") { if (!known) return none(); await auth.sendLink(env, u.origin, ask); return json('{"ok":true}'); }
  if (!await auth.signedIn(req, env)) return u.pathname.startsWith("/api/") && known ? json('{"ok":false}', 401) : known && req.method === "GET" ? (u.pathname === "/" ? page("signin") : to("/")) : none();
  switch (key) {
    case "GET /": return to("/ceo");
    case "GET /ceo": return page("ceo");
    case "GET /game": return page("game");
    case "GET /api/data": return json(await dataJson(env, QUESTS));
    case "GET /api/game": return json(await gameJson(env, QUESTS));
    case "POST /api/status": { const b = await body(req); if (!b || !ids.has(b.id) || !["todo", "doing", "done"].includes(b.s)) return json('{"ok":false}', 400);
      await put(env, "status", b.id, { s: b.s, at: new Date().toISOString(), by: "akhil" }); await auth.log(env, "akhil " + b.s, b.id); return json('{"ok":true}'); }
    case "POST /signout": return new Response('{"ok":true}', { headers: { "content-type": "application/json", "set-cookie": await auth.signOut(env) } });
  }
  return none();
}

export async function handle(req, env, ask = (...a) => fetch(...a)) {
  let r; try { r = await route(req, env, ask); } catch (e) { console.error(e && e.message); r = json('{"ok":false}', 500); } // never shows an error's own words
  const h = new Headers(r.headers); for (const k in SAFE) h.set(k, SAFE[k]);
  return new Response(r.body, { status: r.status, headers: h });
}
