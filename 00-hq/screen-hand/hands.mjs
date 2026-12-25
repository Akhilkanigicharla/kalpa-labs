// Brain's hands: tap through each product's main path like a customer on a phone, with Playwright (Apache-2.0).
// Read-only by construction: every request that is not a GET is dropped (so no form, chat, sign-up, payment or
// message can leave), the main page may only move within the page's own hosts, nothing is typed anywhere, and a
// button that pays, signs up, installs or contacts a person is recorded and NOT tapped. Only links are ever tapped,
// never a bare button, and nothing on an error page. No keys, no sign-ins.
// Use: PW_DIR=/path/with/node_modules node 00-hq/screen-hand/hands.mjs --out DIR [--only id]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const arg = (n, d) => { const i = process.argv.indexOf(n); return i > 0 ? process.argv[i + 1] : d; };
export const STOP = [
  ["pay", /\b(pay|buy|checkout|order now|add to cart|purchase)\b|razorpay|paypal|₹\s?\d|\$\s?\d/i],
  ["download", /\b(download|export)\b|\.(xlsx|csv|pdf|zip)\b/i],
  ["install", /chromewebstore|chrome\.google\.com|add to (chrome|firefox|edge)|\binstall\b|play\.google|apps\.apple|addons\.mozilla/i],
  ["contact", /whatsapp|telegram|t\.me\/|wa\.me\/|mailto:|tel:|\bchat with\b|\bcontact\b|\bcall us\b/i],
  ["sign-up", /\b(pilot|sign ?up|start free|get started|join|subscribe|register|interested|ask for|book|try it|waitlist)\b/i],
];
export const kindOf = (text, href) => (STOP.find(([, rx]) => rx.test(`${text} ${href || ""}`)) || ["page"])[0];

const READ = () => {
  const vis = (e) => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.width > 4 && r.height > 4 && s.visibility !== "hidden" && s.display !== "none" && +s.opacity > 0.1; };
  const bg = (() => { for (const e of [document.body, document.documentElement]) {
    const m = getComputedStyle(e).backgroundColor.match(/[\d.]+/g); if (m && (m.length < 4 || +m[3] > 0.5)) return m.slice(0, 3).map(Number); } return [255, 255, 255]; })();
  const links = [...document.querySelectorAll("a[href], button")].filter(vis).map((e, i) => {
    const r = e.getBoundingClientRect(), cls = String(e.className || "");
    return { i, tag: e.tagName, text: (e.innerText || e.getAttribute("aria-label") || "").replace(/\s+/g, " ").trim().slice(0, 60),
      href: e.getAttribute("href") || "", main: /btn|cta|button|primary/i.test(cls), nav: !!e.closest("header, nav, footer"),
      y: Math.round(r.top + scrollY), h: Math.round(r.height) }; });
  return { title: document.title.slice(0, 120), h1: [...document.querySelectorAll("h1")].filter(vis).map((e) => e.innerText.replace(/\s+/g, " ").trim().slice(0, 120)),
    words: (document.body.innerText || "").trim().split(/\s+/).length, overflow: document.documentElement.scrollWidth - innerWidth,
    light: Math.round((0.2126 * bg[0] + 0.7152 * bg[1] + 0.0722 * bg[2]) / 2.55), links,
    netlify404: /Page not found|Site not found/i.test(document.title + " " + (document.querySelector("h1")?.innerText || "")) };
};

export async function onePage(browser, id, job, out) {
  const dir = path.join(out, id); fs.mkdirSync(dir, { recursive: true });
  const res = { id, url: job.url, steps: [], js_errors: [], bad_requests: [], dropped: [], broken_links: [], end: null };
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, serviceWorkers: "block", deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const own = (u) => { try { return job.hosts.includes(new URL(u).hostname); } catch { return false; } };
  await ctx.route("**/*", (route) => {
    const rq = route.request();
    if (rq.method() !== "GET") { res.dropped.push(`${rq.method()} ${new URL(rq.url()).hostname}`); return route.abort(); }
    if (rq.isNavigationRequest() && rq.frame() === page.mainFrame() && !own(rq.url())) { res.dropped.push(`left for ${new URL(rq.url()).hostname}`); return route.abort(); }
    return route.continue();
  });
  page.on("pageerror", (e) => res.js_errors.push(String(e.message || e).slice(0, 160)));
  page.on("response", (r) => { if (r.status() >= 400 && own(r.url())) res.bad_requests.push(`${r.status()} ${new URL(r.url()).pathname.slice(0, 80)}`); });
  try {
    const first = await page.goto(job.url, { waitUntil: "load", timeout: 45000 });
    res.status = first ? first.status() : 0;
    for (let step = 0; step < 4; step++) {
      await page.waitForTimeout(1500);
      const f = await page.evaluate(READ);
      await page.screenshot({ path: path.join(dir, `step${step}.png`) });
      const at = { step, url: page.url(), title: f.title, h1: f.h1, words: f.words, overflow: f.overflow, light: f.light, netlify404: f.netlify404 };
      const pool = f.links.filter((l) => l.text && !/^(skip|menu|close|en|te|hi|తెలుగు|हिन्दी|english|dark|light)$/i.test(l.text));
      // The money step if the page shows one (looked at, never tapped); otherwise the first main LINK. A bare button is never tapped.
      const money = (l) => !["page", "download"].includes(kindOf(l.text, l.href));
      const pick = pool.find((l) => l.main && !l.nav && money(l)) || pool.find((l) => l.main && money(l))
        || pool.find((l) => l.main && !l.nav && l.tag === "A" && kindOf(l.text, l.href) === "page") || pool.find((l) => !l.nav && money(l));
      at.buttons = pool.filter((l) => l.main).slice(0, 8).map((l) => l.text); at.small_taps = pool.filter((l) => l.main && l.h < 40).length;
      if (step === 0) res.links = [...new Set(pool.map((l) => l.href).filter((h) => h && !/^(#|mailto:|tel:|javascript:)/.test(h))
        .map((h) => { try { return new URL(h, page.url()).href.split("#")[0]; } catch { return ""; } }).filter(own))].slice(0, 40);
      res.steps.push(at);
      if (res.status >= 400 || f.netlify404) { res.end = { kind: "none", why: "error page, nothing tapped" }; break; }
      if (!pick) { res.end = { kind: "none", why: "no main button found" }; break; }
      const kind = kindOf(pick.text, pick.href); at.tap = pick.text; at.tap_kind = kind;
      if (kind !== "page") {       // the money step: look at where it leads, never tap it
        const end = { kind, text: pick.text, target: "" };
        if (pick.href.startsWith("#")) { end.target = "same page"; end.ok = pick.href.length > 1 && (await page.locator(`[id="${pick.href.slice(1).replace(/"/g, "")}"]`).count()) > 0; }
        else if (pick.href && own(new URL(pick.href, page.url()).href)) { const r = await ctx.request.get(new URL(pick.href, page.url()).href, { timeout: 20000 }).catch(() => null);
          end.target = new URL(pick.href, page.url()).pathname; end.ok = !!r && r.status() < 400; }
        else { end.target = pick.href ? new URL(pick.href, page.url()).hostname || pick.href.split(":")[0] : "a button on the page"; end.ok = null; }
        res.end = end; break;
      }
      const before = page.url(), y0 = await page.evaluate(() => scrollY);
      await page.locator("a[href]").filter({ visible: true }).filter({ hasText: pick.text }).first().click({ timeout: 8000 }).catch((e) => { at.tap_failed = String(e.message).split("\n")[0].slice(0, 120); });
      await page.waitForLoadState("load", { timeout: 15000 }).catch(() => {});
      at.moved = page.url() !== before || Math.abs((await page.evaluate(() => scrollY)) - y0) > 40;
      if (at.tap_failed || !at.moved) { res.end = { kind: "stuck", text: pick.text, why: at.tap_failed || "the tap changed nothing" }; break; }
    }
    if (!res.end) res.end = { kind: "long", why: "4 taps without reaching a buy, sign-up, install or contact step" };
    for (const u of res.links || []) { const r = await ctx.request.get(u, { timeout: 15000 }).catch(() => null);
      if (!r || r.status() >= 400) res.broken_links.push(`${r ? r.status() : "no answer"} ${new URL(u).pathname.slice(0, 80)}`); }
  } catch (e) { res.error = String(e.message || e).split("\n")[0].slice(0, 200); await page.screenshot({ path: path.join(dir, "step0.png") }).catch(() => {}); }
  for (const k of ["js_errors", "bad_requests", "dropped", "broken_links"]) res[k] = [...new Set(res[k])].slice(0, 12);
  fs.writeFileSync(path.join(dir, "hands.json"), JSON.stringify(res, null, 1));
  await ctx.close();
  return res;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const out = arg("--out"), only = arg("--only", "");
  if (!out) { console.error("use: hands.mjs --out DIR [--only id]"); process.exit(2); }
  if (fs.existsSync(path.join(HERE, "OFF"))) { console.error("refused: switched off (00-hq/screen-hand/OFF exists)"); process.exit(2); }
  const cfg = JSON.parse(fs.readFileSync(path.join(HERE, "jobs.json"), "utf8"));
  const { chromium } = createRequire(path.join(process.env.PW_DIR || process.cwd(), "x.js"))("playwright");
  const browser = await chromium.launch();
  for (const [id, job] of Object.entries(cfg.jobs)) {
    if (only && id !== only) continue;
    const r = await onePage(browser, id, job, out);
    console.log(id, r.status ?? "-", r.error || `${r.steps.length} step(s), ends at: ${r.end.kind} ${r.end.text || r.end.why || ""}`, `| dropped ${r.dropped.length} | js errors ${r.js_errors.length} | broken links ${r.broken_links.length}`);
    console.log("   ", JSON.stringify({ h1: r.steps[0]?.h1, buttons: r.steps[0]?.buttons, taps: r.steps.map((x) => x.tap), end: r.end, light: r.steps[0]?.light,
      overflow: r.steps[0]?.overflow, words: r.steps[0]?.words, dropped: r.dropped, bad: r.bad_requests, broken: r.broken_links, js: r.js_errors }).slice(0, 900));
  }
  await browser.close();
}
