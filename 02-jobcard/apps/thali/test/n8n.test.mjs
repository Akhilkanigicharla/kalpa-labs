// n8n workflow files: valid JSON, inactive, every connection points at a real node, no secrets in the repo.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';

const dir = new URL('../n8n/', import.meta.url);
const files = readdirSync(dir).filter((f) => f.endsWith('.json'));

test('three workflows, all importable and inactive', () => {
  assert.deepEqual(files.sort(), ['thali-food-data-qa.json', 'thali-health-check.json', 'thali-whatsapp-meal-logger.json']);
  for (const f of files) {
    const text = readFileSync(new URL(f, dir), 'utf8');
    const w = JSON.parse(text);
    assert.equal(w.active, false, `${f} must stay inactive until Akhil's go`);
    const names = new Set(w.nodes.map((n) => n.name));
    assert.equal(names.size, w.nodes.length, `${f} duplicate node names`);
    for (const [from, c] of Object.entries(w.connections)) {
      assert.ok(names.has(from), `${f}: ${from}`);
      for (const out of c.main) for (const link of out) assert.ok(names.has(link.node), `${f}: -> ${link.node}`);
    }
    for (const n of w.nodes) {
      assert.match(n.type, /^n8n-nodes-base\./);
      if (n.credentials) for (const c of Object.values(n.credentials)) assert.equal(c.id, '', `${f}: ${n.name} credential must be picked in n8n`);
    }
    assert.doesNotMatch(text, /sk-or-v1-|Bearer [A-Za-z0-9]{20,}|EAA[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}/, `${f} has a secret`);
    // every Code node at least parses as a function body
    for (const n of w.nodes.filter((x) => x.type === 'n8n-nodes-base.code')) assert.doesNotThrow(() => new Function('$input', '$', '$now', 'Buffer', n.parameters.jsCode), `${f}: ${n.name}`);
  }
});

test('WhatsApp workflow only replies to inbound messages and caps text', () => {
  const w = JSON.parse(readFileSync(new URL('thali-whatsapp-meal-logger.json', dir), 'utf8'));
  const code = w.nodes.find((n) => n.name === 'WhatsApp -> meal').parameters.jsCode;
  const run = new Function('$input', code);
  const out = run({ all: () => [{ json: { body: { entry: [{ changes: [{ value: { metadata: { phone_number_id: 'P' },
    messages: [{ from: '91999', type: 'text', text: { body: 'rendu idli ' + 'x'.repeat(900) } }, { from: '91888', type: 'image' }], statuses: [{}] } }] }] } } }] });
  assert.equal(out.length, 2);
  assert.equal(out[0].json.text.length, 300);
  assert.equal(out[1].json.kind, 'image');
});
