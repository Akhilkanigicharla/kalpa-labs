#!/usr/bin/env bash
# How long Google's free model takes from this server, the way n8n asks it. Key on stdin; prints codes and times only.
read -r K; export K
docker exec -i -e K kalpa-n8n-n8n-1 node - <<'JS' 2>&1 | cut -c1-220
const https = require('https');
const body = JSON.stringify({ model: 'gemini-3.5-flash-lite', temperature: 0.3, max_tokens: 400, messages: [{ role: 'user', content: 'Give two short tips for a tidy desk.' }] });
const ask = keep => new Promise(ok => {
  const t = Date.now(); let conn = 0, first = 0, n = 0;
  const r = https.request('https://generativelanguage.googleapis.com/v1beta/openai/chat/completions', { method: 'POST', agent: keep, headers: { 'content-type': 'application/json', 'content-length': Buffer.byteLength(body), authorization: 'Bearer ' + process.env.K } }, s => {
    first = Date.now() - t; s.on('data', d => n += d.length); s.on('end', () => ok(`${s.statusCode}, ${n} bytes, retry-after ${s.headers['retry-after'] || '-'} | connected ${conn} ms, first byte ${first} ms, done ${Date.now() - t} ms`));
  });
  r.on('socket', s => s.once('connect', () => conn = Date.now() - t));
  setTimeout(() => { r.destroy(); ok(`cut at 60 s | connected ${conn} ms, first byte ${first} ms`); }, 60000).unref();
  r.on('error', e => ok(`${e.code || e.message} after ${Date.now() - t} ms`)); r.end(body);
});
(async () => { const a = new https.Agent({ keepAlive: true }); for (let i = 0; i < 6; i++) { console.log('  model', i + 1, await ask(i % 2 ? a : undefined)); await new Promise(k => setTimeout(k, 4000)); } process.exit(0); })();
JS
