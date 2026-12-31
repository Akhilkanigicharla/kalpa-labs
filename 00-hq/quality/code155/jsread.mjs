// Reads JavaScript and TypeScript files as a syntax tree (typescript, Apache-2.0) and lists what the 155 code checks ask about.
// stdin: {"files":[{"path","server"}],"root"} · stdout: {"hits":{key:[[file,line,note]]},"stats":{...}}. Runs nothing it reads.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { faults } from './jsfaults.mjs';

const require = createRequire(path.join(process.env.CODE155_TOOLS || path.join(path.dirname(new URL(import.meta.url).pathname), 'tools'), 'x.js'));
const ts = require('typescript');
const K = ts.SyntaxKind;
export const LIMITS = { lines: 60, paths: 15, depth: 4, inputs: 5 };

const isFn = n => ts.isFunctionLike(n) && n.body;
const BRANCH = new Set([K.IfStatement, K.ConditionalExpression, K.ForStatement, K.ForInStatement, K.ForOfStatement, K.WhileStatement, K.DoStatement, K.CaseClause, K.CatchClause]);
const LOGIC = new Set([K.AmpersandAmpersandToken, K.BarBarToken, K.QuestionQuestionToken]);
const NEST = new Set([K.IfStatement, K.ForStatement, K.ForInStatement, K.ForOfStatement, K.WhileStatement, K.DoStatement, K.SwitchStatement, K.TryStatement]);

function walk(node, visit) { visit(node); ts.forEachChild(node, c => walk(c, visit)); }

function nameOf(fn) {
  if (fn.name) return fn.name.getText();
  const p = fn.parent;
  if (p && (ts.isVariableDeclaration(p) || ts.isPropertyAssignment(p) || ts.isPropertyDeclaration(p)) && p.name) return p.name.getText();
  return p && ts.isCallExpression(p) ? `the function given to ${p.expression.getText().slice(0, 40)}` : 'a function without a name';
}

/** Ways through a function (McCabe), without the functions inside it. */
function paths(fn) {
  let n = 1;
  const go = x => {
    if (x !== fn && isFn(x)) return;
    if (BRANCH.has(x.kind)) n += 1;
    if (ts.isBinaryExpression(x) && LOGIC.has(x.operatorToken.kind)) n += 1;
    ts.forEachChild(x, go);
  };
  go(fn);
  return n;
}

/** Deepest nesting inside a function; "else if" stays on the same level. */
function depth(fn) {
  let most = 0;
  const go = (x, d) => {
    if (x !== fn && isFn(x)) return;
    const elseIf = ts.isIfStatement(x) && ts.isIfStatement(x.parent) && x.parent.elseStatement === x;
    const now = NEST.has(x.kind) && !elseIf ? d + 1 : d;
    most = Math.max(most, now);
    ts.forEachChild(x, c => go(c, now));
  };
  go(fn, 0);
  return most;
}

/** How many "a ? b : c" sit inside each other. */
function choices(node) {
  if (!ts.isConditionalExpression(node)) return 0;
  const strip = n => (ts.isParenthesizedExpression(n) ? strip(n.expression) : n);
  return 1 + Math.max(choices(strip(node.whenTrue)), choices(strip(node.whenFalse)));
}

function shape(sf, line, put, stats) {
  walk(sf, n => {
    if (ts.isConditionalExpression(n) && !ts.isConditionalExpression(n.parent) && choices(n) >= 3) put('nested-choice', n, `${choices(n)} choices inside each other`);
    if (n.kind === K.AnyKeyword) put('any', n, 'any');
    if (!isFn(n)) return;
    const len = line(n.end) - line(n.getStart()) + 1, name = nameOf(n);
    const wholeFile = /the function given to (describe|test|it|\()/.test(name) || ts.isParenthesizedExpression(n.parent);
    stats.functions += 1;
    if (len > LIMITS.lines && !wholeFile) put('long-function', n, `${name}: ${len} lines`);
    if (paths(n) > LIMITS.paths) put('many-paths', n, `${name}: ${paths(n)} ways through it`);
    if (depth(n) > LIMITS.depth) put('deep', n, `${name}: ${depth(n)} steps in`);
    if (n.parameters.length > LIMITS.inputs) put('many-inputs', n, `${name}: ${n.parameters.length} inputs`);
    const top = ts.isFunctionDeclaration(n) ? n : n.parent?.parent?.parent;
    const exported = top && ts.canHaveModifiers(top) && ts.getModifiers(top)?.some(m => m.kind === K.ExportKeyword);
    if (exported && (ts.isFunctionDeclaration(n) || ts.isVariableDeclaration(n.parent))) {
      stats.exported += 1;
      const typed = sf.fileName.endsWith('ts') || sf.fileName.endsWith('tsx');
      if (!typed && !ts.getLeadingCommentRanges(sf.text, top.pos)) put('no-note', n, name);
    }
  });
}

/** Two or more comment lines in a row that are code switched off. */
function oldCode(sf, put) {
  const lines = sf.text.split('\n');
  for (let i = 0; i < lines.length; i += 1) {
    let j = i;
    while (j < lines.length && /^\s*\/\/(?!\/)/.test(lines[j])) j += 1;
    if (j - i >= 2) {
      const code = lines.slice(i, j).map(l => l.replace(/^\s*\/\/ ?/, '')).join('\n');
      const strong = (code.match(/[;{}]\s*$/gm) || []).length >= (j - i) / 2 && /[=(]/.test(code);
      const t = strong && ts.createSourceFile('x.ts', code, ts.ScriptTarget.Latest);
      if (t && !t.parseDiagnostics.length) put('old-code', i + 1, `${j - i} lines of code kept as a comment`);
    }
    i = Math.max(i, j);
  }
}

/** Names of the files and packages a file loads. */
function imports(sf) {
  const out = [];
  walk(sf, n => {
    if ((ts.isImportDeclaration(n) || ts.isExportDeclaration(n)) && n.moduleSpecifier) out.push(n.moduleSpecifier.text);
    const loads = ts.isCallExpression(n) && (n.expression.kind === K.ImportKeyword || n.expression.getText() === 'require');
    if (loads && n.arguments[0] && ts.isStringLiteralLike(n.arguments[0])) out.push(n.arguments[0].text);
  });
  return out;
}

export function read(files, root) {
  const hits = {}, stats = { files: 0, functions: 0, exported: 0, lines: 0, imports: {} };
  for (const f of files) {
    const text = fs.readFileSync(path.join(root, f.path), 'utf8');
    const kind = /\.tsx?$/.test(f.path) ? undefined : ts.ScriptKind.JS;
    const sf = ts.createSourceFile(f.path, text, ts.ScriptTarget.Latest, true, kind);
    const line = pos => sf.getLineAndCharacterOfPosition(pos).line + 1;
    const lines = text.split('\n');
    const put = (key, at, note) => {
      const n = typeof at === 'number' ? at : line(at.getStart());
      if (/(eng-check|eng-audit|code155):\s*ok\s+\S{3,}/i.test(`${lines[n - 2] || ''}\n${lines[n - 1] || ''}`)) return;
      (hits[key] ||= []).push([f.path, n, String(note).replace(/\s+/g, ' ').slice(0, 140)]);
    };
    stats.files += 1;
    stats.lines += lines.length;
    stats.imports[f.path] = imports(sf);
    shape(sf, line, put, stats);
    oldCode(sf, put);
    faults(ts, sf, { put, line, lines, server: f.server, file: f.path });
  }
  return { hits, stats };
}

if (process.argv[1] && import.meta.url.endsWith(path.basename(process.argv[1]))) {
  const job = JSON.parse(fs.readFileSync(0, 'utf8'));
  process.stdout.write(JSON.stringify(read(job.files, job.root)));
}
