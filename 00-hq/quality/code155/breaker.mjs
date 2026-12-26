// Checks 139 and 141: runs a product's own tests on the files that take money, unlock or keep customer data, notes which lines ran,
// then breaks those files on purpose, one small change at a time, and counts how many breaks the tests notice.
//   node breaker.mjs <checkout> <product id> [breaks per file, 16]      prints {"path": {"covered": 91, "caught": 84, "line": 40}}
// Tests that need a browser or fail before anything is broken are left out. The checkout's files are put back after each break.
import { spawnSync } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { basename, dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { tmpdir } from 'node:os';

const HERE = dirname(fileURLToPath(import.meta.url));
const ts = createRequire(join(process.env.CODE155_TOOLS || join(HERE, 'tools'), 'node_modules/x.js'))('typescript');
const CODE = /\.(m?js|ts)$/;
const TEST = /\.test\.(m?js|ts)$|^test\.mjs$|^dom_smoke\.mjs$/;

function under(root, path) {
  const dir = join(root, dirname(path)), name = basename(path);
  if (!existsSync(dir)) return [];
  const walk = (f) => (statSync(f).isDirectory() ? (/node_modules|dist|\.output/.test(f) ? [] : readdirSync(f).flatMap((n) => walk(join(f, n)))) : [f]);
  return readdirSync(dir).filter((n) => n.startsWith(name)).flatMap((n) => walk(join(dir, n)));
}

function home(file) { // the folder a test expects to be started from
  let d = dirname(file);
  while (!existsSync(join(d, 'package.json')) && dirname(d) !== d && !existsSync(join(d, '.git'))) d = dirname(d);
  return existsSync(join(d, 'package.json')) ? d : dirname(dirname(file));
}

function run(files, env = {}) {
  const groups = Map.groupBy(files, home);
  return [...groups].every(([cwd, list]) => {
    const vitest = list[0].endsWith('.ts');
    const args = vitest ? ['node_modules/vitest/vitest.mjs', 'run', '--bail=1', ...list] : ['--test', '--test-force-exit', ...list];
    return spawnSync('node', args, { cwd, env: { ...process.env, ...env }, timeout: 60000, stdio: 'ignore' }).status === 0;
  });
}

function linesRun(folder, file, text) { // null = this test never opened the file
  const starts = [0]; for (const m of text.matchAll(/\n/g)) starts.push(m.index + 1);
  let ran = null;
  for (const f of readdirSync(folder)) {
    for (const r of JSON.parse(readFileSync(join(folder, f), 'utf8')).result) {
      if (r.url !== 'file://' + file) continue;
      const on = new Array(starts.length).fill(true);
      for (const fn of r.functions) for (const x of fn.ranges) starts.forEach((s, i) => { const line = text.slice(s, starts[i + 1]); const at = s + (line.length - line.trimStart().length); if (at >= x.startOffset && at < x.endOffset) on[i] = x.count > 0; });
      ran = ran ? ran.map((v, i) => v || on[i]) : on;
    }
  }
  return ran;
}

const SWAP = { '>=': '>', '<=': '<', '>': '>=', '<': '<=', '===': '!==', '!==': '===', '&&': '||', '||': '&&', '+': '-', '-': '+', '*': '/', '/': '*' };
function breaks(file, text) {
  const out = [], src = ts.createSourceFile(file, text, ts.ScriptTarget.Latest, true);
  const add = (a, b, to) => out.push({ a, b, to, line: src.getLineAndCharacterOfPosition(a).line + 1 });
  (function walk(n) {
    if (ts.isBinaryExpression(n)) {
      const op = n.operatorToken, words = ts.isStringLiteralLike(n.left) || ts.isStringLiteralLike(n.right) || ts.isTemplateExpression(n.left) || ts.isTemplateExpression(n.right);
      if (SWAP[op.getText()] && !(op.getText() === '+' && words)) add(op.getStart(), op.end, SWAP[op.getText()]);
    }
    if (ts.isIfStatement(n)) add(n.expression.getStart(), n.expression.end, `!(${n.expression.getText()})`);
    if (ts.isNumericLiteral(n) && !ts.isPropertyAssignment(n.parent) && Number(n.text) < 1000) add(n.getStart(), n.end, String(Number(n.text) + 1));
    if (n.kind === ts.SyntaxKind.TrueKeyword) add(n.getStart(), n.end, 'false');
    if (n.kind === ts.SyntaxKind.FalseKeyword) add(n.getStart(), n.end, 'true');
    ts.forEachChild(n, walk);
  })(src);
  return out;
}

const codeLine = (l) => l.trim() && !/^\s*(\/\/|\*|\/\*|[})\]];?,?$|import\b)/.test(l);
function main([rootArg, id, many = '16']) {
  const root = resolve(rootArg), p = JSON.parse(readFileSync(join(HERE, 'products.json'))).products.find((x) => x.id === id), out = {};
  const tests = p.tests.flatMap((t) => under(root, t)).filter((f) => TEST.test(basename(f)) && !/\.(live|browser|e2e)\./.test(f));
  const seen = tests.map((t) => {
    const cov = mkdtempSync(join(tmpdir(), 'c155-'));
    return { t, ok: run([t], { NODE_V8_COVERAGE: cov }), cov };
  }).filter((x) => x.ok);
  for (const file of p.key.flatMap((k) => under(root, k)).filter((f) => CODE.test(f) && !TEST.test(basename(f)) && basename(f) !== 'bench.js')) {
    const text = readFileSync(file, 'utf8'), lines = text.split('\n'), isTs = file.endsWith('.ts');
    const stem = basename(file).replace(CODE, '');
    const by = seen.map((s) => ({ ...s, ran: isTs ? (new RegExp(`['"/]${stem}(\\.ts)?['"]`).test(readFileSync(s.t, 'utf8')) ? [] : null) : linesRun(s.cov, file, text) })).filter((s) => s.ran);
    const want = lines.map((l, i) => [l, i]).filter(([l]) => codeLine(l)), hit = ([, i]) => by.some((s) => s.ran[i]);
    const all = breaks(file, text), step = Math.max(1, all.length / Number(many));
    const pick = Array.from({ length: Math.min(all.length, Number(many)) }, (_, i) => all[Math.floor(i * step)]);
    const missed = [];
    try {
      for (const b of by.length ? pick : []) {
        const near = isTs ? by : by.filter((s) => s.ran[b.line - 1]);
        if (!near.length) { missed.push(b); continue; }
        writeFileSync(file, text.slice(0, b.a) + b.to + text.slice(b.b));
        if (run(near.map((s) => s.t))) missed.push(b);
      }
    } finally { writeFileSync(file, text); }
    const holes = want.filter((w) => !hit(w)).map(([, i]) => i + 1);
    out[file.slice(root.length + 1)] = {
      covered: isTs && by.length ? null : Math.round(100 * (want.length - holes.length) / Math.max(1, want.length)), caught: pick.length ? Math.round(100 * (by.length ? pick.length - missed.length : 0) / pick.length) : null,
      line: missed[0]?.line ?? holes[0] ?? 1, breaks: pick.length, tests: by.length, unnoticed: missed.map((b) => `${b.line}: ${text.slice(b.a, b.b).slice(0, 60)} -> ${b.to.slice(0, 60)}`),
    };
  }
  seen.forEach((s) => rmSync(s.cov, { recursive: true, force: true }));
  console.log(JSON.stringify(out, null, 1));
}
main(process.argv.slice(2));
