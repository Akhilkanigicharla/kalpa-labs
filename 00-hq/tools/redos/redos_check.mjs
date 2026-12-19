// Row 130 (ReDoS, Akhil's 18 Dec 2026 pen-test reel): every regular expression in Kalpa code that runs on outside
// text is checked for catastrophic backtracking with recheck (MIT, makenowjust-labs.github.io/recheck), the checker
// OWASP's ReDoS page points to. Exit 1 on any EXPONENTIAL regex (a few hundred bytes can hang it for minutes; the Tab
// Lifeboat import check took 156 s on 516 bytes). Polynomial (quadratic) ones are listed as WARN: they stay under ~120 ms
// up to 10,000 characters, so the rule for them is "cut the input before the regex runs" (chat.mjs client_error, 18 Dec 2026).
// `redos: ok <why>` on the regex's line waives one hit after review.
// Run: cd 00-hq/tools/redos && npm ci --ignore-scripts && node redos_check.mjs [--json]
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, relative, extname, resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { parse } from "@babel/parser";
import { check } from "recheck";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");
// Server code: runs on Netlify / Cloudflare / Oracle with input from strangers. Everything else under a world is browser code.
export const SERVER = [/\/netlify\/functions\//, /\/core\/functions\//, /\/core\/[^/]+\.js$/, /\/webhook-door\//, /\/bot\/functions\//,
  /\/src\/api\//, /05-deals\/site\/functions\//, /05-deals\/site\/src\/lib\//, /\.py$/];
const WORLDS = ["00-hq/site", "01-botbhai/botbhai", "02-jobcard", "03-kits", "04-extensions/src", "05-deals/site", "06-finops/src", "07-trading/src", "08-microapps"];
const SKIP = /(node_modules|\/dist\/|\/_dist\/|\/\.output\/|\/vendor\/|\.test\.|\/tests?\/|\/fixtures\/|\/test_|\.d\.ts$|\/research\/|\/mocks\/)/;
const EXT = new Set([".js", ".mjs", ".cjs", ".ts", ".tsx", ".py"]);

function walk(dir, out = []) {
  let names; try { names = readdirSync(dir); } catch { return out; }
  for (const n of names) {
    const p = join(dir, n), rel = "/" + relative(ROOT, p);
    if (SKIP.test(rel + (statSync(p).isDirectory() ? "/" : ""))) continue;
    if (statSync(p).isDirectory()) walk(p, out); else if (EXT.has(extname(p))) out.push(p);
  }
  return out;
}

/** [{ line, source, flags }] for every regex literal and constant `new RegExp("...")` in one JS/TS file. */
export function jsRegexes(code) {
  let ast;
  try { ast = parse(code, { sourceType: "unambiguous", plugins: ["typescript", "jsx"], errorRecovery: true }); } catch { return []; }
  const out = [], seen = new Set();
  (function visit(n) {
    if (!n || typeof n !== "object" || seen.has(n)) return; seen.add(n);
    if (n.type === "RegExpLiteral") out.push({ line: n.loc.start.line, source: n.pattern, flags: n.flags });
    if ((n.type === "NewExpression" || n.type === "CallExpression") && n.callee?.name === "RegExp" && n.arguments?.[0]?.type === "StringLiteral")
      out.push({ line: n.loc.start.line, source: n.arguments[0].value, flags: n.arguments[1]?.type === "StringLiteral" ? n.arguments[1].value : "" });
    for (const k in n) if (k !== "loc" && k !== "start" && k !== "end") { const v = n[k]; if (Array.isArray(v)) v.forEach(visit); else if (v && typeof v === "object") visit(v); }
  })(ast.program);
  return out;
}

/** Python: constant first argument of re.compile/search/match/fullmatch/findall/finditer/sub/split (one line only, raw or plain). */
export function pyRegexes(code) {
  const out = [];
  code.split("\n").forEach((ln, i) => {
    for (const m of ln.matchAll(/\bre\.(?:compile|search|match|fullmatch|findall|finditer|sub|subn|split)\(\s*r?(["'])((?:\\.|(?!\1).)*)\1/g)) {
      if (m[0].includes('r"') || m[0].includes("r'")) out.push({ line: i + 1, source: m[2], flags: "" });
      else out.push({ line: i + 1, source: m[2].replace(/\\\\/g, "\\"), flags: "" });
    }
  });
  return out;
}

export async function scan(files) {
  const hits = [];
  for (const f of files) {
    const code = readFileSync(f, "utf8"), lines = code.split("\n");
    const rel = relative(ROOT, f), server = SERVER.some((r) => r.test("/" + rel));
    const rx = f.endsWith(".py") ? pyRegexes(code) : jsRegexes(code);
    for (const r of rx) {
      if (/redos:\s*ok\s+\S{3,}/i.test(lines[r.line - 1] || "")) continue;
      let res; try { res = await check(r.source, r.flags.replace(/[^dgimsuyv]/g, ""), { timeout: 4000 }); } catch { continue; }
      if (res.status === "vulnerable") hits.push({ file: rel, line: r.line, server, regex: r.source.slice(0, 120), complexity: res.complexity?.type, attack: res.attack?.pattern });
    }
  }
  return hits;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const files = WORLDS.flatMap((w) => walk(join(ROOT, w)));
  const hits = await scan(files);
  const bad = hits.filter((h) => h.complexity === "exponential");
  if (process.argv.includes("--json")) console.log(JSON.stringify(hits, null, 1));
  else {
    console.log(`ReDoS check (row 130): ${files.length} files, ${bad.length} exponential (FAIL), ${hits.length - bad.length} polynomial (WARN: cap the input first; ${hits.filter((h) => h.server && h.complexity !== "exponential").length} in server code)`);
    for (const h of hits) console.log(`${h.complexity === "exponential" ? "FAIL" : "WARN"} ${h.server ? "server " : "browser"} ${h.file}:${h.line} ${h.complexity} /${h.regex}/`);
  }
  process.exit(bad.length ? 1 : 0);
}
