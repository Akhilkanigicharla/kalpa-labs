// Kalpa QR Pro Worker: dynamic-code redirects at /<slug>, the owner API under /api, abuse reports, daily clean-up.
// Every API route is rate limited (limits.js: per account or per hashed address, 429 + Retry-After); bodies are size-capped (http.js).
import { HttpError, cors, csv, json, log, page, readJson, text } from "./http.js";
import { account, createAccount, deleteAccount, isPro } from "./auth.js";
import { bulk, create, everything, history, list, remove, update } from "./codes.js";
import { codesCsv, stats, statsCsv } from "./stats.js";
import { claim } from "./pro.js";
import { copyDesign, logo, parse, setDefault, setDesign } from "./designs.js";
import { flag, isAdmin, reports, setOff, targets } from "./admin.js";
import { REASONS, lang, msgPage, notFoundPage, reportPage, thanksPage } from "./pages.js";
import { scan } from "./scan.js";
import { hit, sweep } from "./limits.js";
import { isSlugish } from "./validate.js";
import { newId, sha256 } from "./ids.js";

const DESIGN_BYTES = 262_144; // a design can carry its logo (a small PNG) the first time
const who = async (req) => (await sha256(`${req.headers.get("CF-Connecting-IP") || "?"}|${new Date().toISOString().slice(0, 10)}`)).slice(0, 24);

async function api(req, env, url) {
  const db = env.DB;
  const [, , a, b, c] = url.pathname.split("/"); // /api/a/b/c
  const m = req.method;
  if (a === "health" && m === "GET") return json(200, { ok: true });
  if (a === "accounts" && !b && m === "POST") {
    await hit(db, "signup", await who(req));
    const { key } = await createAccount(db);
    return json(201, { key, note: "Save this key. It is the only way into your codes, and we can't see or reset it." });
  }
  if (a === "report" && m === "POST") return report(req, env, await readJson(req, 2048));
  if (a === "admin") return admin(req, env, url, b, c);
  let acct;
  try { acct = await account(db, req); } catch (e) {
    if (e.code === "bad_key") await hit(db, "badkey", await who(req));
    throw e;
  }
  const writes = m === "POST" || m === "PATCH" || m === "DELETE";
  await hit(db, writes ? "write" : "read", acct.id);
  if (a === "me" && m === "GET") return json(200, { pro: isPro(acct), pro_until: acct.pro_until, created_at: acct.created_at, free_codes: Number(env.FREE_CODES) || 3, design: parse(acct.design) });
  if (a === "me" && m === "PATCH") return json(200, await setDefault(db, acct, await readJson(req, DESIGN_BYTES)));
  if (a === "logos" && b && m === "GET") return json(200, await logo(db, acct, b), { "Cache-Control": "private, max-age=31536000, immutable" });
  if (a === "me" && m === "DELETE") { await deleteAccount(db, acct.id); return json(200, { deleted: true }); }
  if (a === "pro" && b === "claim" && m === "POST") return json(200, await claim(db, env, acct, await readJson(req)));
  if (a === "export" && m === "GET") return csv("kalpa-qr-codes.csv", codesCsv(await everything(db, acct), env.SHORT_ORIGIN));
  if (a === "codes" && !b) {
    if (m === "GET") return json(200, await list(db, acct, { limit: url.searchParams.get("limit"), before: url.searchParams.get("before") || "" }));
    if (m === "POST") return json(201, await create(db, env, acct, await readJson(req)));   // a new code takes a design without a new logo (a stored logo goes by its hash)
  }
  if (a === "codes" && b === "design" && !c && m === "POST") return json(200, await copyDesign(db, acct, await readJson(req, DESIGN_BYTES)));
  if (a === "codes" && b && c === "design" && m === "PATCH") return json(200, await setDesign(db, acct, b, await readJson(req, DESIGN_BYTES)));
  if (a === "codes" && b === "bulk" && m === "POST") { await hit(db, "bulk", acct.id); return json(201, await bulk(db, env, acct, await readJson(req, 393_216))); }
  if (a === "codes" && b && !c) {
    if (m === "PATCH") return json(200, await update(db, env, acct, b, await readJson(req)));
    if (m === "DELETE") return json(200, await remove(db, acct, b));
  }
  if (a === "codes" && b && c === "stats" && m === "GET") {
    const s = await stats(db, acct, b, url.searchParams.get("days"));
    return url.searchParams.get("format") === "csv" ? csv(`kalpa-qr-${s.code.slug}-scans.csv`, statsCsv(s)) : json(200, s);
  }
  if (a === "codes" && b && c === "history" && m === "GET") return json(200, await history(db, acct, b));
  throw new HttpError(404, "no_route", "Not found.");
}

async function admin(req, env, url, b, c) {
  if (!(await isAdmin(req, env))) throw new HttpError(404, "no_route", "Not found.");
  const db = env.DB;
  if (b === "reports" && req.method === "GET") return json(200, await reports(db, Number(url.searchParams.get("limit")) || 100));
  if (b === "targets" && req.method === "GET") return json(200, await targets(db, url.searchParams.get("after") || ""));
  if (b === "flag" && req.method === "POST") return json(200, await flag(db, (await readJson(req, 65_536)).slugs));
  if (b === "off" && req.method === "POST") { const j = await readJson(req); return json(200, await setOff(db, String(j.slug), j.off !== false, j.reason || "")); }
  throw new HttpError(404, "no_route", "Not found.");
}

async function report(req, env, body) {
  await hit(env.DB, "report", await who(req));
  const slug = String(body.c ?? body.slug ?? "");
  const reason = REASONS.includes(body.reason) ? body.reason : "other";
  if (!isSlugish(slug)) throw new HttpError(400, "bad_code", "That code name isn't valid.");
  await env.DB.prepare("INSERT INTO reports (id, slug, reason, created_at) VALUES (?1, ?2, ?3, ?4)").bind(newId("rp"), slug, reason, Date.now()).run();
  log("report", { slug, reason });
  return json(201, { ok: true });
}

export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url);
    const extra = cors(req, env);
    try {
      if (url.pathname.startsWith("/api/")) {
        if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: extra });
        const res = await api(req, env, url);
        for (const [k, v] of Object.entries(extra)) res.headers.set(k, v);
        return res;
      }
      const l = lang(req);
      if (url.pathname === "/report" && req.method === "GET") return page(200, reportPage(l, url.searchParams.get("c") || ""));
      if (url.pathname === "/report" && req.method === "POST") {
        const f = await req.formData().catch(() => null);
        try { await report(req, env, { c: f?.get("c"), reason: f?.get("reason") }); }
        catch (e) { if (e instanceof HttpError) return page(e.status, msgPage(l, e.message)); throw e; }
        return page(200, thanksPage(l));
      }
      if (url.pathname === "/robots.txt") return text("User-agent: *\nDisallow: /\n");
      const slug = url.pathname.slice(1);
      if ((req.method === "GET" || req.method === "HEAD") && isSlugish(slug)) return await scan(req, env, ctx, slug);
      if (url.pathname === "/") return Response.redirect(env.APP_ORIGIN + "/qr/", 302);
      return page(404, notFoundPage(l));
    } catch (e) {
      if (e instanceof HttpError) {
        const h = e.retryAfter ? { "Retry-After": String(e.retryAfter), ...extra } : extra;
        return json(e.status, { error: e.code, message: e.message }, h);
      }
      log("error", { path: url.pathname, msg: String(e?.message || e).slice(0, 300) });
      return json(500, { error: "server", message: "Something went wrong on our side. Your codes still work. Please try again." }, extra);
    }
  },
  async scheduled(_evt, env) {
    await sweep(env.DB);
  },
};
