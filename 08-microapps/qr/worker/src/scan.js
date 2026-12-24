// A scan: find the code, count it (country + device class only; no IP or user agent is kept), then redirect
// or show the check page. Bots and link-preview fetchers are not counted.
import { page, redirect } from "./http.js";
import { checkPage, lang, notFoundPage, offPage } from "./pages.js";

const BOT = /bot|crawl|spider|slurp|preview|facebookexternalhit|whatsapp|telegram|slack|discord|skype|curl|wget|python|go-http|java\/|headless|lighthouse|monitor|uptime/i;

export function device(ua = "") {
  if (!ua || BOT.test(ua)) return null;
  if (/ipad|tablet|kindle|silk|playbook/i.test(ua) || (/android/i.test(ua) && !/mobile/i.test(ua))) return "tablet";
  if (/mobi|iphone|ipod|android|windows phone/i.test(ua)) return "mobile";
  return "desktop";
}

export async function count(db, codeId, country, dev, now = Date.now()) {
  const day = new Date(now).toISOString().slice(0, 10);
  const c = /^[A-Z]{2}$/.test(country || "") ? country : "XX";
  await db.prepare("INSERT INTO scans (code_id, day, country, device, n) VALUES (?1, ?2, ?3, ?4, 1) ON CONFLICT(code_id, day, country, device) DO UPDATE SET n = n + 1")
    .bind(codeId, day, c, dev).run();
}

export async function scan(req, env, ctx, slug, now = Date.now()) {
  const l = lang(req);
  const row = await env.DB.prepare("SELECT id, target, disabled, interstitial, check_until, flagged FROM codes WHERE slug = ?1").bind(slug).first();
  if (!row) return page(404, notFoundPage(l));
  if (row.disabled) return page(410, offPage(l, slug));
  const dev = req.method === "GET" ? device(req.headers.get("User-Agent") || "") : null;
  if (dev) {
    const job = count(env.DB, row.id, req.cf?.country, dev, now).catch((e) => console.log(JSON.stringify({ evt: "count_fail", msg: String(e) })));
    if (ctx?.waitUntil) ctx.waitUntil(job); else await job;
  }
  const http = /^https?:/.test(row.target);
  if (!http || row.interstitial || row.flagged || Number(row.check_until) > now) return page(200, checkPage(l, slug, row.target));
  return redirect(row.target);
}
