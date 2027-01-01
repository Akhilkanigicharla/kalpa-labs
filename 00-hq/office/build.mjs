// Puts the two pages, the sign-in pages and the quest list into one file the Worker can serve: _assets.js (never committed).
//   node 00-hq/office/build.mjs
// Every script is named by its hash in the page's security policy, so nothing else can run there.
import { readFileSync, writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { fileURLToPath } from "node:url";
import path from "node:path";

const HERE = path.dirname(fileURLToPath(import.meta.url)), read = f => readFileSync(path.join(HERE, f), "utf8").replace(/\r/g, "");
const D3 = { url: "https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js", sri: "sha384-CjloA8y00+1SDAUkjs099PVfnY2KmDC2BZnws9kh8D/lX1s46w6EPhpXdqMfjK6i" };
const FONTS = "https://fonts.googleapis.com/css2?family=Rozha+One&family=Anek+Latin:wght@400;500;600;700&family=Anek+Telugu:wght@400;600&display=swap";

// The quests, their points and the levels, read out of the Kingdom itself so there is only one copy of the game.
export function game(page = read("pages/kingdom.html")) {
  const cut = (a, b) => { const i = page.indexOf(a), j = page.indexOf(b, i); if (i < 0 || j < 0) throw new Error("the Kingdom page changed: no " + a); return page.slice(i, j); };
  const code = cut("const UNITS=[", "// Agents' builds") + cut("const WEIGHT=", "const WORLD_ICON") + cut("const xpOf=", "const TITLES");
  return new Function(`${code};return {levels:LV,worlds:UNITS.map(u=>({id:u.id,name:u.short})),quests:TASKS.map(t=>({id:t.id,u:t.u,xp:xpOf(t),title:t.t,win:t.ch,agent:t.c}))}`)();
}

export function questRows(g = game(), who = JSON.parse(read("quests.json"))) {
  const lost = [...g.quests.filter(q => !who[q.id]).map(q => q.id), ...Object.keys(who).filter(id => !g.quests.some(q => q.id === id))];
  if (lost.length) throw new Error("quests.json and the Kingdom disagree on: " + lost.join(", "));
  return g.quests.map(q => ({ id: q.id, data: { ...who[q.id], world: q.u, title: q.title, win: q.win, agent: q.agent } }));
}

const js = (...files) => files.map(f => `<script>\n${read(f)}</script>`).join("\n");
const bar = (href, label) => `<nav class="of-top" aria-label="Your pages"><a href="${href}">${label}</a><button type="button" data-signout>Sign out</button></nav>`;
const BAR_CSS = `.of-top{display:flex;gap:8px;justify-content:flex-end;max-width:1040px;margin:0 auto;padding:10px 16px 0}.of-top a,.of-top button{min-height:44px;display:inline-flex;align-items:center;padding:0 14px;border-radius:999px;border:1px solid var(--rule);background:var(--panel);color:var(--fg);font:600 14px var(--f-body,"Anek Latin",sans-serif);text-decoration:none;cursor:pointer}.of-top :focus-visible{outline:2px solid var(--accent);outline-offset:2px}`;

function pages() {
  const g = game(), GAME = JSON.stringify({ levels: g.levels, worlds: g.worlds, quests: g.quests.map(({ id, u, xp }) => ({ id, u, xp })) });
  const head = title => `<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex"><title>${title}</title>`;
  const ceo = `${head("CEO Room")}<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="${FONTS}">
<style>${read("client/tokens.css")}${read("../design/tap.css")}${read("pages/ceo/office.css")}</style>
<script src="${D3.url}" integrity="${D3.sri}" crossorigin="anonymous"></script>
<script>const GAME=${GAME};</script>
${js("client/net.js", "client/ui.js", "client/game-calc.js", "client/dash.js")}</head><body>${bar("/game", "Kingdom game")}<div id="dash-root">
${read("pages/ceo/ceo.html")}</div>
${js("pages/ceo/office.js", "pages/ceo/rooms.js", "pages/ceo/team.js", "pages/ceo/company.js", "pages/ceo/tree.js", "client/company-now.js", "../design/tap.js")}
</body></html>`;
  const kingdom = read("pages/kingdom.html"), body = kingdom.indexOf('<div class="wrap">');
  const play = `<!doctype html>\n<html lang="en"><head><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex">
<style>:root{color-scheme:light;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}html{scroll-padding-top:env(safe-area-inset-top,0px)}body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style>
${kingdom.slice(0, body)}<style>${BAR_CSS}</style>\n${js("client/net.js", "client/ui.js", "client/game-db.js")}</head><body>${bar("/ceo", "CEO Room")}\n${kingdom.slice(body)}</body></html>`;
  const plain = f => read(f).replace("/*TOKENS*/", () => read("client/tokens.css")).replace("</title>", `</title><link rel="stylesheet" href="${FONTS}">`);
  return { ceo, game: play, signin: plain("pages/signin.html"), open: plain("pages/open.html") };
}

export function csp(html) {
  const scripts = [...html.matchAll(/<script(?: data-kl-tap)?>([\s\S]*?)<\/script>/g)].map(m => `'sha256-${createHash("sha256").update(m[1]).digest("base64")}'`);
  return ["default-src 'none'", `script-src ${[...new Set(scripts)].join(" ")}${html.includes(D3.url) ? " " + D3.url : ""}`, "style-src 'unsafe-inline' https://fonts.googleapis.com", "font-src https://fonts.gstatic.com",
    "img-src 'self' data:", "connect-src 'self'", "base-uri 'none'", "form-action 'none'", "frame-ancestors 'none'"].join("; ");
}

export function build(out = path.join(HERE, "_assets.js")) {
  const P = Object.fromEntries(Object.entries(pages()).map(([k, html]) => [k, { html, csp: csp(html) }]));
  writeFileSync(out, `export const PAGES = ${JSON.stringify(P)};\nexport const QUESTS = ${JSON.stringify(JSON.stringify(questRows()))};\n`);
  return Object.fromEntries(Object.entries(P).map(([k, v]) => [k, v.html.length]));
}
if (process.argv[1] === fileURLToPath(import.meta.url)) console.log(build());
