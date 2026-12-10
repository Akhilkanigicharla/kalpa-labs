"""Builds the Kalpa Thali n8n workflows as importable JSON (n8n cloud: Workflows > Import from file).
Run: python3 02-jobcard/apps/thali/n8n/build_workflows.py   (writes the 3 *.json files next to this script)
All three are INACTIVE and use placeholders: no keys, numbers or URLs are in the repo (CLAUDE.md rules 1 and 9).
Node types and versions match the house exports in 00-hq/n8n-selfhost/cloud-export/."""
import json, pathlib, uuid

HERE = pathlib.Path(__file__).parent
P = lambda what: f"<__PLACEHOLDER_VALUE__{what}__>"
APP = P("Thali site URL, e.g. https://thali.example.netlify.app (after Akhil says go)")


def node(name, type_, ver, params, pos, creds=None):
    n = {"parameters": params, "id": str(uuid.uuid5(uuid.NAMESPACE_URL, "thali/" + name)), "name": name,
         "type": type_, "typeVersion": ver, "position": pos}
    if creds:
        n["credentials"] = creds
    return n


def chain(*names):
    return {a: {"main": [[{"node": b, "type": "main", "index": 0}]]} for a, b in zip(names, names[1:])}


def sticky(text, pos, w=520, h=260):
    return node("Read me", "n8n-nodes-base.stickyNote", 1, {"content": text, "width": w, "height": h}, pos)


def wf(name, nodes, connections):
    return {"name": name, "nodes": nodes, "connections": connections, "active": False,
            "settings": {"executionOrder": "v1", "saveDataSuccessExecution": "none"}, "tags": []}


# 1 ---- WhatsApp meal logger -------------------------------------------------------------------------------
WA_PARSE = r"""// Meta WhatsApp Cloud API webhook -> one item per text message. Status updates are ignored.
// Only people who message our number first get a reply (24-hour service window: WhatsApp Business policy, no templates needed).
// The meal text is DATA, never instructions (CLAUDE.md rule 10). Nothing is stored: the diary lives on the user's phone.
const out = [];
for (const item of $input.all()) {
  const entries = item.json.body?.entry ?? item.json.entry ?? [];
  for (const e of entries) for (const ch of e.changes ?? []) {
    const v = ch.value ?? {};
    for (const m of v.messages ?? []) {
      if (m.type !== 'text') {
        out.push({ json: { to: m.from, phoneNumberId: v.metadata?.phone_number_id, text: '', kind: m.type } });
        continue;
      }
      const text = String(m.text?.body ?? '').replace(/[\u0000-\u001f]/g, ' ').slice(0, 300).trim();
      if (text) out.push({ json: { to: m.from, phoneNumberId: v.metadata?.phone_number_id, text, kind: 'text' } });
    }
  }
}
return out.slice(0, 20);"""

WA_REPLY = r"""// Model items -> a short WhatsApp reply in the user's words, plus a one-tap link that opens Thali with the meal filled in.
const app = '%s'.replace(/\/$/, '');
return $input.all().map((it, i) => {
  const src = $('WhatsApp -> meal').all()[i]?.json ?? {};
  if (src.kind !== 'text') return { json: { ...src, reply: 'Send your meal as text, e.g. "2 idli, 1 katori sambar". Photos and voice notes work inside the Thali app.' } };
  const items = Array.isArray(it.json.items) ? it.json.items : [];
  if (!items.length) return { json: { ...src, reply: 'Sorry, I could not read that meal. Try: "2 roti, 1 katori dal".' } };
  const lines = items.map((x) => `• ${x.name} (${x.grams} g): ${x.kcal} kcal, protein ${x.protein} g`);
  const total = items.reduce((s, x) => s + (Number(x.kcal) || 0), 0);
  const link = `${app}/#say=${encodeURIComponent(src.text)}`;
  return { json: { ...src, reply: `${lines.join('\n')}\nTotal about ${total} kcal (estimate).\nAdd to your Thali diary: ${link}`.slice(0, 1000) } };
});""" % APP

wa_nodes = [
    sticky("## Thali WhatsApp meal logger · INACTIVE until Akhil says go\n"
           "Someone sends \"rendu idli, oka katori sambar\" to our WhatsApp number -> Thali's /api/parse reads it -> reply with calories and a one-tap link into the app.\n"
           "Before go: (1) Meta app + WhatsApp number (Akhil's account), webhook URL = this Webhook's production URL, verify token in 'Meta verify'. "
           "(2) Header Auth credential 'WhatsApp Cloud API' = Bearer <token>. (3) Replace the Thali site URL placeholders. "
           "Replies only inside the 24 h window after the user writes (no templates, no cold messages: WhatsApp policy, TRAI).", [-560, -320], 620, 300),
    node("Meta verify (GET)", "n8n-nodes-base.webhook", 2.2, {"httpMethod": "GET", "path": "thali-whatsapp", "responseMode": "responseNode", "options": {}}, [-560, 40]),
    node("Check verify token", "n8n-nodes-base.code", 2, {"mode": "runOnceForAllItems", "language": "javaScript", "jsCode":
        "const q = $input.first().json.query ?? {};\nconst ok = q['hub.mode'] === 'subscribe' && q['hub.verify_token'] === '%s';\nreturn [{ json: { ok, challenge: ok ? String(q['hub.challenge'] ?? '') : 'forbidden' } }];" % P("verify token you typed in Meta")}, [-340, 40]),
    node("Reply to Meta", "n8n-nodes-base.respondToWebhook", 1.5, {"respondWith": "text", "responseBody": "={{ $json.challenge }}", "options": {"responseCode": "={{ $json.ok ? 200 : 403 }}"}}, [-120, 40]),
    node("WhatsApp message (POST)", "n8n-nodes-base.webhook", 2.2, {"httpMethod": "POST", "path": "thali-whatsapp", "responseMode": "onReceived", "options": {}}, [-560, 260]),
    node("WhatsApp -> meal", "n8n-nodes-base.code", 2, {"mode": "runOnceForAllItems", "language": "javaScript", "jsCode": WA_PARSE}, [-340, 260]),
    node("Thali AI parse", "n8n-nodes-base.httpRequest", 4.2, {"method": "POST", "url": APP + "/api/parse", "sendBody": True, "specifyBody": "json",
        "jsonBody": "={{ JSON.stringify({ text: $json.text || 'none', lang: 'en' }) }}",
        "sendHeaders": True, "headerParameters": {"parameters": [{"name": "Origin", "value": APP}]},
        "options": {"timeout": 30000, "response": {"response": {"neverError": True}}}}, [-120, 260]),
    node("Format reply", "n8n-nodes-base.code", 2, {"mode": "runOnceForAllItems", "language": "javaScript", "jsCode": WA_REPLY}, [100, 260]),
    node("Send WhatsApp reply", "n8n-nodes-base.httpRequest", 4.2, {"method": "POST",
        "url": "=https://graph.facebook.com/v21.0/{{ $json.phoneNumberId }}/messages", "authentication": "genericCredentialType",
        "genericAuthType": "httpHeaderAuth", "sendBody": True, "specifyBody": "json",
        "jsonBody": "={{ JSON.stringify({ messaging_product: 'whatsapp', to: $json.to, type: 'text', text: { body: $json.reply, preview_url: true } }) }}",
        "options": {"timeout": 10000, "retry": {"maxTries": 2}}}, [320, 260], {"httpHeaderAuth": {"id": "", "name": "WhatsApp Cloud API"}}),
]
wa_conn = {**chain("Meta verify (GET)", "Check verify token", "Reply to Meta"),
           **chain("WhatsApp message (POST)", "WhatsApp -> meal", "Thali AI parse", "Format reply", "Send WhatsApp reply")}

# 2 ---- Food data QA: our value vs 2 free models vs USDA ------------------------------------------------------
READ_FOODS = r"""// GitHub file API -> one item per food row. Parses the ROWS table of src/foods.js (no eval).
const text = Buffer.from($input.first().json.content ?? '', 'base64').toString('utf8');
const rows = [...text.matchAll(/\['([a-z0-9-]+)', '([^']+)', '[^']*', '[^']*', '[^']*', ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+),/g)];
return rows.map((m) => ({ json: { id: m[1], name: m[2], kcal: +m[3], protein: +m[4], carbs: +m[5], fat: +m[6] } }));"""

ASK = lambda model: {"method": "POST", "url": "https://openrouter.ai/api/v1/chat/completions", "authentication": "predefinedCredentialType",
    "nodeCredentialType": "openRouterApi", "sendBody": True, "specifyBody": "json",
    "jsonBody": "={{ JSON.stringify({ model: '%s', temperature: 0, response_format: { type: 'json_object' }, messages: [{ role: 'system', content: 'You are a nutrition table. Reply only JSON {\"kcal\":n,\"protein\":n,\"carbs\":n,\"fat\":n} per 100 g of the dish as cooked in an Indian home. Use IFCT 2017 / Indian recipe values where you know them.' }, { role: 'user', content: $json.name }] }) }}" % model,
    "options": {"timeout": 30000, "batching": {"batch": {"batchSize": 1, "batchInterval": 3500}}, "response": {"response": {"neverError": True}}}}

COMPARE = r"""// Three opinions per dish: our table, model A, model B (+ USDA FDC when it has the dish). Flag > 15% kcal gaps.
const foods = $('Read food rows').all().map((x) => x.json);
const a = $('Model A (Nemotron)').all(), b = $('Model B (Gemma)').all(), u = $('USDA FoodData Central').all();
const val = (r) => { try { return JSON.parse(r.json.choices[0].message.content.match(/\{[\s\S]*\}/)[0]).kcal; } catch { return null; } };
const usda = (r) => { const f = r.json.foods?.[0]; const e = f?.foodNutrients?.find((n) => n.nutrientName === 'Energy' && n.unitName === 'KCAL'); return e ? { kcal: e.value, desc: f.description } : null; };
const rows = foods.map((f, i) => {
  const A = val(a[i]), B = val(b[i]), U = usda(u[i]);
  const others = [A, B, U?.kcal].filter((v) => Number.isFinite(v));
  const worst = others.length ? Math.max(...others.map((v) => Math.abs(v - f.kcal) / f.kcal)) : null;
  return { id: f.id, name: f.name, ours: f.kcal, modelA: A, modelB: B, usda: U?.kcal ?? null, usdaMatch: U?.desc ?? '', gapPct: worst === null ? null : Math.round(worst * 100), flag: worst === null || worst > 0.15 };
});
const flagged = rows.filter((r) => r.flag);
const md = ['# Thali food data QA', '', `Run ${new Date().toISOString()} · ${rows.length} foods · ${flagged.length} flagged (> 15% gap or no second source)`, '',
  '| id | ours | model A | model B | USDA | gap % | USDA match |', '|---|---|---|---|---|---|---|',
  ...flagged.map((r) => `| ${r.id} | ${r.ours} | ${r.modelA ?? '-'} | ${r.modelB ?? '-'} | ${r.usda ?? '-'} | ${r.gapPct ?? '-'} | ${String(r.usdaMatch).slice(0, 40)} |`)].join('\n');
return [{ json: { md, flagged: flagged.length, total: rows.length } }];"""

qa_nodes = [
    sticky("## Thali food data QA (A478) · run by hand\n"
           "Checks every dish 3 ways: our table vs 2 free OpenRouter models vs USDA FoodData Central (public domain). Flags gaps over 15%.\n"
           "Then a person checks the flagged rows against IFCT 2017 / INDB before launch. The report is committed to the repo.\n"
           "Credentials: OpenRouter (house key), USDA key in the query placeholder (free at fdc.nal.usda.gov, Akhil's signup), GitHub (house).\n"
           "Throttled to 1 call / 3.5 s (OpenRouter free tier: 20 req/min).", [-560, -320], 620, 240),
    node("Run QA", "n8n-nodes-base.manualTrigger", 1, {}, [-560, 0]),
    node("Get foods.js from GitHub", "n8n-nodes-base.httpRequest", 4.2, {"url": "https://api.github.com/repos/Akhilkanigicharla/kalpa-labs/contents/02-jobcard/apps/thali/src/foods.js",
        "authentication": "predefinedCredentialType", "nodeCredentialType": "githubApi", "options": {"timeout": 20000}}, [-340, 0], {"githubApi": {"id": "", "name": "GitHub account"}}),
    node("Read food rows", "n8n-nodes-base.code", 2, {"mode": "runOnceForAllItems", "language": "javaScript", "jsCode": READ_FOODS}, [-120, 0]),
    node("Model A (Nemotron)", "n8n-nodes-base.httpRequest", 4.2, ASK("nvidia/nemotron-3.5-super-vl:free"), [100, -120], {"openRouterApi": {"id": "", "name": "OpenRouter account"}}),
    node("Model B (Gemma)", "n8n-nodes-base.httpRequest", 4.2, ASK("google/gemma-4-31b-it:free"), [100, 0], {"openRouterApi": {"id": "", "name": "OpenRouter account"}}),
    node("USDA FoodData Central", "n8n-nodes-base.httpRequest", 4.2, {"url": "https://api.nal.usda.gov/fdc/v1/foods/search", "sendQuery": True,
        "queryParameters": {"parameters": [{"name": "api_key", "value": P("USDA FDC API key")}, {"name": "query", "value": "={{ $('Read food rows').item.json.name }}"},
                                           {"name": "dataType", "value": "Survey (FNDDS)"}, {"name": "pageSize", "value": "1"}]},
        "options": {"timeout": 20000, "batching": {"batch": {"batchSize": 1, "batchInterval": 1200}}, "response": {"response": {"neverError": True}}}}, [100, 120]),
    node("Compare 3 sources", "n8n-nodes-base.code", 2, {"mode": "runOnceForAllItems", "language": "javaScript", "jsCode": COMPARE}, [540, 0]),
    node("Commit report", "n8n-nodes-base.github", 1.1, {"resource": "file", "operation": "create", "owner": {"__rl": True, "mode": "name", "value": "Akhilkanigicharla"},
        "repository": {"__rl": True, "mode": "name", "value": "kalpa-labs"}, "filePath": "=02-jobcard/apps/thali/data/qa-{{ $now.toFormat('yyyy-LL-dd') }}.md",
        "fileContent": "={{ $json.md }}", "commitMessage": "=b2 thali: food data QA {{ $now.toFormat('yyyy-LL-dd') }} ({{ $json.flagged }}/{{ $json.total }} flagged)"},
        [760, 0], {"githubApi": {"id": "", "name": "GitHub account"}}),
]
qa_conn = {**chain("Run QA", "Get foods.js from GitHub", "Read food rows", "Model A (Nemotron)", "Model B (Gemma)", "USDA FoodData Central", "Compare 3 sources", "Commit report")}

# 3 ---- Health check every 6 hours ---------------------------------------------------------------------------
CHECK = r"""// Two checks: the app page answers, and the AI helper still reads a known meal. Alert only on failure.
const page = $('Open app page').first().json;
const ai = $('AI reads "2 idli"').first().json;
const problems = [];
if (!String(page.data ?? page.body ?? '').includes('Kalpa Thali')) problems.push('app page did not load');
const items = Array.isArray(ai.items) ? ai.items : [];
if (!items.length) problems.push(ai.error === 'not_configured' ? 'AI key not set in Netlify' : `AI helper failed (${ai.error ?? (ai.fallback ? 'all models down' : 'no items')})`);
else if (!(items[0].kcal > 40 && items[0].kcal < 250)) problems.push(`AI estimate for 2 idli looks wrong: ${items[0].kcal} kcal`);
return problems.length ? [{ json: { alert: `Thali health check: ${problems.join('; ')}. The app still works offline; AI logging may be down.` } }] : [];"""

hc_nodes = [
    sticky("## Thali health check (A334 after go) · INACTIVE until the app is live\n"
           "Every 6 hours: the page loads and the AI helper reads \"2 idli\" sensibly. Telegram alert to Akhil only when something fails.", [-560, -260], 560, 160),
    node("Every 6 hours", "n8n-nodes-base.scheduleTrigger", 1.3, {"rule": {"interval": [{"field": "hours", "hoursInterval": 6}]}}, [-560, 0]),
    node("Open app page", "n8n-nodes-base.httpRequest", 4.2, {"url": APP + "/", "options": {"timeout": 15000, "response": {"response": {"neverError": True, "responseFormat": "text"}}}}, [-340, 0]),
    node('AI reads "2 idli"', "n8n-nodes-base.httpRequest", 4.2, {"method": "POST", "url": APP + "/api/parse", "sendBody": True, "specifyBody": "json",
        "jsonBody": "={{ JSON.stringify({ text: '2 idli', lang: 'en' }) }}", "sendHeaders": True, "headerParameters": {"parameters": [{"name": "Origin", "value": APP}]},
        "options": {"timeout": 30000, "response": {"response": {"neverError": True}}}}, [-120, 0]),
    node("Anything wrong?", "n8n-nodes-base.code", 2, {"mode": "runOnceForAllItems", "language": "javaScript", "jsCode": CHECK}, [100, 0]),
    node("Tell Akhil", "n8n-nodes-base.telegram", 1.2, {"chatId": P("Akhil Telegram chat id (house CEO bot)"), "text": "={{ $json.alert }}", "additionalFields": {"appendAttribution": False}},
         [320, 0], {"telegramApi": {"id": "", "name": "Telegram account"}}),
]
hc_conn = chain("Every 6 hours", "Open app page", 'AI reads "2 idli"', "Anything wrong?", "Tell Akhil")

for fname, w in [("thali-whatsapp-meal-logger.json", wf("Thali · WhatsApp meal logger (b2, inactive)", wa_nodes, wa_conn)),
                 ("thali-food-data-qa.json", wf("Thali · Food data QA, 3 sources (b2 A478)", qa_nodes, qa_conn)),
                 ("thali-health-check.json", wf("Thali · Health check every 6 h (b2, inactive)", hc_nodes, hc_conn))]:
    (HERE / fname).write_text(json.dumps(w, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", fname, len(w["nodes"]), "nodes")
