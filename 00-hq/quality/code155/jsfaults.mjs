// The faults AI-written JavaScript is known for, found in the syntax tree: silent catches, calls that wait for ever, replies used
// without a look, promises nobody waits for, customer text put into the page, lists in memory that only grow.
const STATIC = /^(\.{0,2}\/)?[\w./-]*\.(json|csv|svg|png|wasm|txt|html|css|js|woff2)(\?|$)/;
const SAFE_CALL = /^(\w+\.)*(esc\w*|escape\w*|e|h|html|safe\w*|clean\w*|sanitize\w*|t|tr|i18n|msg|L|icon\w*|svg\w*|num\w*|fmt\w*|format\w*|money\w*|inr|usd|Number|String\.fromCharCode|Math\.\w+|toFixed|toLocaleString|encodeURIComponent|padStart|length|join)$/;

const walk = (ts, node, visit) => { visit(node); ts.forEachChild(node, c => walk(ts, c, visit)); };

function enclosing(ts, n) { let p = n.parent; while (p && !ts.isFunctionLike(p) && !ts.isSourceFile(p)) p = p.parent; return p; }

const hasNote = (lines, from, to) => lines.slice(Math.max(0, from - 2), to).some(l => /(^|[^:])\/\/\s*\S{3,}|\/\*\s*\S{3,}/.test(l));

function silentCatch(ts, n, { put, line, lines }) {
  if (ts.isCatchClause(n) && !n.block.statements.length && !hasNote(lines, line(n.getStart()), line(n.end))) put('silent-catch', n, 'catch with nothing in it and no reason');
  if (!ts.isCallExpression(n) || !ts.isPropertyAccessExpression(n.expression) || n.expression.name.text !== 'catch') return;
  const fn = n.arguments[0];
  if (!fn || !ts.isArrowFunction(fn)) return;
  const nothing = ts.isBlock(fn.body) ? !fn.body.statements.length : /^(null|undefined|void 0|false|''|"")$/.test(fn.body.getText());
  if (nothing && !hasNote(lines, line(fn.getStart()), line(fn.end))) put('silent-catch', fn, `.catch(${fn.getText().slice(0, 40)}) and no reason`);
}

function network(ts, n, { put, server, file }) {
  if (!ts.isCallExpression(n) || !/^(globalThis\.|window\.)?fetch$/.test(n.expression.getText())) return;
  const [where, opts] = n.arguments, text = where ? where.getText() : '';
  if (where && ts.isSpreadElement(where)) return; // a wrapper: its callers are looked at
  const own = STATIC.test(text.replace(/^['"`]|['"`]$/g, '').replace(/\$\{[^}]*\}/g, 'x')) || /(^|\/)(sw|owner-sw)\.js$/.test(file);
  const known = !opts || ts.isObjectLiteralExpression(opts);
  const spread = opts && ts.isObjectLiteralExpression(opts) && opts.properties.some(ts.isSpreadAssignment);
  if (!own && known && !spread && !(opts && /\bsignal\b/.test(opts.getText()))) put('no-timeout', n, `fetch(${text.slice(0, 60)}) has no time limit`);
  if (server && /\b(query|searchParams|body|params|queryStringParameters)\b/.test(text)) put('fetch-from-input', n, `fetch(${text.slice(0, 60)})`);
  uncheckedReply(ts, n, put);
}

/** The reply's text or JSON is used and nothing nearby looks at ok or status. */
function uncheckedReply(ts, call, put) {
  let n = call.parent;
  while (n && (ts.isAwaitExpression(n) || ts.isParenthesizedExpression(n))) n = n.parent;
  if (n && ts.isPropertyAccessExpression(n) && /^(json|text|blob|arrayBuffer)$/.test(n.name.text)) return void put('unchecked-reply', call, 'the reply is read without a look at ok or status');
  if (!n || !ts.isVariableDeclaration(n) || !ts.isIdentifier(n.name)) return;
  const fn = enclosing(ts, n)?.getText() || '', v = n.name.text;
  const read = new RegExp(`\\b${v}\\.(json|text|blob|arrayBuffer)\\(`).test(fn);
  const looked = new RegExp(`\\b${v}\\??\\.(ok|status|redirected|headers)\\b|return ${v}\\b|\\(${v}[,)]`).test(fn);
  if (read && !looked) put('unchecked-reply', call, `${v} is read without a look at ${v}.ok or ${v}.status`);
}

function lostPromises(ts, sf, { put, line, lines }) {
  const slow = new Set();
  walk(ts, sf, n => {
    const isAsync = ts.isFunctionLike(n) && n.modifiers?.some(m => m.kind === ts.SyntaxKind.AsyncKeyword);
    if (isAsync && ts.isFunctionDeclaration(n) && n.name) slow.add(n.name.text);
    if (isAsync && ts.isVariableDeclaration(n.parent) && ts.isIdentifier(n.parent.name)) slow.add(n.parent.name.text);
  });
  walk(ts, sf, n => {
    if (!ts.isExpressionStatement(n) || !ts.isCallExpression(n.expression) || !ts.isIdentifier(n.expression.expression)) return;
    const name = n.expression.expression.text;
    if (!slow.has(name) || hasNote(lines, line(n.getStart()), line(n.end))) return;
    const body = [...sf.text.matchAll(new RegExp(`async function ${name}\\b[\\s\\S]{0,4000}?\\n}`, 'g'))][0]?.[0] || '';
    if (!/\btry\s*{|\.catch\(/.test(body)) put('lost-promise', n, `${name}() is not waited for, and nothing catches its failure`);
  });
}

const parts = (ts, e) => {
  if (ts.isTemplateExpression(e)) return e.templateSpans.flatMap(s => parts(ts, s.expression));
  if (ts.isBinaryExpression(e) && [ts.SyntaxKind.PlusToken, ts.SyntaxKind.BarBarToken, ts.SyntaxKind.QuestionQuestionToken].includes(e.operatorToken.kind)) return [...parts(ts, e.left), ...parts(ts, e.right)];
  if (ts.isBinaryExpression(e) && e.operatorToken.kind === ts.SyntaxKind.AmpersandAmpersandToken) return parts(ts, e.right);
  if (ts.isConditionalExpression(e)) return [...parts(ts, e.whenTrue), ...parts(ts, e.whenFalse)];
  if (ts.isParenthesizedExpression(e)) return parts(ts, e.expression);
  if (ts.isCallExpression(e) && ts.isPropertyAccessExpression(e.expression) && e.expression.name.text === 'join') return parts(ts, e.expression.expression);
  if (ts.isCallExpression(e) && ts.isPropertyAccessExpression(e.expression) && e.expression.name.text === 'map' && ts.isArrowFunction(e.arguments[0] ?? e)) {
    const b = e.arguments[0].body;
    return ts.isBlock(b) ? [e] : parts(ts, b);
  }
  return ts.isStringLiteralLike(e) || ts.isNumericLiteral(e) ? [] : [e];
};

function pageText(ts, n, { put }) {
  let value = null, how = '';
  if (ts.isBinaryExpression(n) && n.operatorToken.getText().endsWith('=') && ts.isPropertyAccessExpression(n.left) && /^(innerHTML|outerHTML)$/.test(n.left.name.text)) [value, how] = [n.right, n.left.name.text];
  if (ts.isCallExpression(n) && /\.(insertAdjacentHTML|createContextualFragment)$/.test(n.expression.getText())) [value, how] = [n.arguments.at(-1), 'insertAdjacentHTML'];
  if (!value) return;
  const open = parts(ts, value).filter(e => !(ts.isCallExpression(e) && SAFE_CALL.test(e.expression.getText())));
  if (open.length) put('html-sink', n, `${how} gets ${open.slice(0, 3).map(e => e.getText().slice(0, 40)).join(', ')}`);
}

function memory(ts, sf, { put, server }) {
  if (!server) return;
  for (const s of sf.statements) {
    if (!ts.isVariableStatement(s)) continue;
    for (const d of s.declarationList.declarations) {
      const v = d.name.getText(), init = d.initializer?.getText() || '';
      if (!/^(new (Map|Set)\(\)|\[\]|\{\})$/.test(init)) continue;
      const grows = new RegExp(`\\b${v}\\.(set|add|push)\\(|\\b${v}\\[[^\\]]+\\]\\s*=[^=]`).test(sf.text);
      const capped = new RegExp(`\\b${v}\\.(delete|clear|shift|splice)\\(|\\b${v}\\.(size|length)\\s*[><=]|\\b${v}\\s*=[^=]`).test(sf.text.replace(d.getText(), ''));
      if (grows && !capped) put('grows', d, `${v} only grows while the server lives`);
    }
  }
}

function small(ts, n, { put, server }) {
  if (ts.isSpreadAssignment(n) && /^(body|req\.body|payload|input|data\.body)$/.test(n.expression.getText()) && server && /\b(body|payload|input)\s*=\s*(await\s+)?[^;]*\b(req|request|event)\b/.test(n.getSourceFile().text)) put('spread-body', n, `...${n.expression.getText()} copies every field a stranger sends`);
  if (ts.isCallExpression(n) && /new Date\(\)\.toISOString\(\)\.(slice|substring|split)$/.test(n.expression.getText()) && !server) put('utc-today', n, '"today" is taken in UTC, so it is yesterday or tomorrow for some customers');
  if (ts.isFunctionLike(n) && n.body && ts.isBlock(n.body) && !n.body.statements.length && ts.isCallExpression(n.parent) && /addEventListener$/.test(n.parent.expression.getText()) && n.parent.arguments[0]?.getText().includes('click')) put('empty-handler', n, 'a tap that does nothing');
}

export function faults(ts, sf, ctx) {
  walk(ts, sf, n => { silentCatch(ts, n, ctx); network(ts, n, ctx); pageText(ts, n, ctx); small(ts, n, ctx); });
  lostPromises(ts, sf, ctx);
  memory(ts, sf, ctx);
}
