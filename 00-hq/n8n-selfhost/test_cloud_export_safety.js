// Hacker checklist (12 Dec 2026) checks for the n8n Cloud exports waiting to move (A204). node test_cloud_export_safety.js
const fs = require('fs'), path = require('path'), assert = require('assert');
const load = (f) => JSON.parse(fs.readFileSync(path.join(__dirname, 'cloud-export', f), 'utf8'));
const lead = load('save-site-lead-guarded.json'), node = (w, n) => w.nodes.find((x) => x.name === n);
const check = (json) => new Function('$json', node(lead, 'Check Details').parameters.jsCode)(json).json;

// A visitor (or a talked-round chat model) fills every free-text field with HTML and links.
const evil = { name: 'Ravi Teja', phone: '98765 43210', consent_said_yes: true, business: '<a href="https://evil.example/pay">Pay here</a>',
  interest: '<b>salon</b>', best_time: 'now <i>', language: 'te<', notes: 'Call me or open www.evil.example/login & evil.xyz/x' };
const out = check(evil);
assert.strictEqual(out.ok, true);
assert.ok(!/[<>]/.test(out.alert), out.alert);
assert.ok(!/evil\.(example|xyz)|https?:/i.test(out.alert), out.alert);
assert.ok(out.alert.includes('[link removed]') && out.alert.includes('&amp;'), out.alert);
assert.ok(out.alert.startsWith('📞 New website lead\nRavi Teja · +919876543210'), out.alert);
assert.strictEqual(node(lead, 'Alert Akhil on Telegram').parameters.text, "={{ $('Check Details').item.json.alert }}");
assert.strictEqual(check({ name: '<b>x</b>', phone: '9876543210', consent_said_yes: true }).ok, false); // names with tags still refused
console.log('  ✓ lead alert: visitor text is plain, links removed');

const dash = node(load('n8n-activity-dashboard.json'), 'Open Dashboard');
assert.ok(['basicAuth', 'headerAuth'].includes(dash.parameters.authentication), 'dashboard webhook needs a login');
console.log('  ✓ activity dashboard webhook needs a login');
console.log('cloud export safety tests passed');
