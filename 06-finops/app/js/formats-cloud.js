// Parsers for cloud billing and log exports: Azure OpenAI (Cost Management export), AWS Bedrock (CUR 2.0 / Data Exports,
// and model invocation logs), Google Vertex AI / Gemini API (Cloud Billing export to BigQuery, saved as CSV or JSON).
// Billing rows carry the amount the cloud actually charged ("billed"); the app shows that as the truth and uses list
// prices only for what-ifs. Token direction and model come from the meter / usage type / SKU text, which the clouds
// write in their own ways, so every rule here has a fixture in tests/fixtures/usage/.
import { pick, toInt, toNum, maybeJson } from "./csv.js";
import { rec } from "./formats-api.js";

// "input" / "output" / "cache" from a meter, usage type or SKU description.
export function direction(text) {
  const t = String(text || "").toLowerCase().replace(/[_-]/g, " ");
  if (/\bcache(d)?\b.*\b(read|hit|inp(ut)?)\b|\bcached\b|\bcache read/.test(t)) return "cr";
  if (/\bcache\b.*\b(write|creation|storage)\b/.test(t)) return "cw";
  if (/\b(outp|output|completion|response|generated)\b/.test(t)) return "out";
  if (/\b(inp|input|prompt|context)\b/.test(t)) return "in";
  return null;
}

const UNIT = (u) => {
  const s = String(u || "").toLowerCase();
  if (/(^|\D)1\s?m\b|million/.test(s)) return 1e6;
  if (/(^|\D)1\s?k\b|1000|thousand/.test(s)) return 1e3;
  return 1;
};

function tokenRec(base, dir, qty) {
  const f = { ...base, inTok: 0, outTok: 0, cr: 0, cw: 0, req: 0 };
  if (dir === "out") f.outTok = qty;
  else if (dir === "cr") { f.cr = qty; f.inTok = qty; }
  else if (dir === "cw") { f.cw = qty; f.inTok = qty; }
  else f.inTok = qty;
  return rec(f);
}

function tagsOf(v) {
  const j = maybeJson(v);
  if (Array.isArray(j)) return Object.fromEntries(j.filter((x) => x && x.key).map((x) => [String(x.key).toLowerCase(), x.value]));
  if (j && typeof j === "object") return Object.fromEntries(Object.entries(j).map(([k, x]) => [k.toLowerCase(), x]));
  const out = {};   // Azure CSV: "\"feature\": \"support\",\"team\": \"x\""
  for (const m of String(v || "").matchAll(/"([^"]+)"\s*:\s*"([^"]*)"/g)) out[m[1].toLowerCase()] = m[2];
  return out;
}

const featureTag = (t) => t.feature || t.app || t.application || t.service || t.workload || t["cost-center"] || t.team || null;
const customerTag = (t) => t.customer || t.tenant || t.client || null;

// Azure meter names look like "gpt-4o-0806-Inp-glbl Tokens", "GPT 4o mini Outp regional Tokens" or "gpt-4o-cached-inp-glbl".
export function azureModel(meter) {
  const words = String(meter || "").toLowerCase().replace(/\btokens?\b/g, " ").split(/[\s_-]+/).filter(Boolean);
  const stop = /^(inp|input|outp|output|cached|cache|cchd|glbl|global|regional|regnl|data|zone|dzone|dz|batch|standard|provisioned|ptu|prompt|completion)$/;
  const kept = [];
  for (const w of words) { if (stop.test(w)) break; if (!/^\d{4}$/.test(w)) kept.push(w); }
  return kept.join("-").replace(/^gpt-(\d)/, "gpt-$1");
}

export function azure(r) {
  const cat = String(pick(r, "metercategory", "meter_category", "servicename") || "");
  if (!/cognitive|openai|foundry|ai services/i.test(cat)) return { skip: `not an Azure OpenAI meter (${cat.slice(0, 30)})` };
  const meter = pick(r, "metername", "meter_name", "meter") || "", sub = pick(r, "metersubcategory") || "";
  const dir = direction(meter);
  if (!dir) return { skip: `meter is not a token meter (${String(meter).slice(0, 40)})` };
  const tags = tagsOf(pick(r, "tags"));
  const qty = Math.round((toNum(pick(r, "quantity", "usagequantity", "consumedquantity")) || 0) * UNIT(pick(r, "unitofmeasure", "unit_of_measure", "consumedunit")));
  const cost = toNum(pick(r, "costinbillingcurrency", "cost", "pretaxcost", "billedcost", "costinusd"));
  const resource = String(pick(r, "resourcename", "resourceid", "instancename") || "").split("/").pop();
  return tokenRec({ ts: pick(r, "date", "usagedatetime", "chargeperiodstart"), provider: "azure", model: azureModel(meter) || String(sub),
    feature: featureTag(tags) || resource, customer: customerTag(tags), billed: cost,
    billedCur: pick(r, "billingcurrency", "billingcurrencycode", "currency") || "USD", batch: /batch/i.test(meter) }, dir, qty);
}

// "USE1-Claude3.5Sonnet-input-tokens" -> "claude-3-5-sonnet"; the model id column wins when the export has one.
export function bedrockModel(usageType) {
  const s = String(usageType || "").replace(/^[A-Z]{2,4}\d?-/, "").replace(/-(input|output|cache).*$/i, "").replace(/-?(batch|tokens?)$/i, "");
  return s.replace(/([a-z])([A-Z0-9])/g, "$1-$2").replace(/(\d)([A-Za-z])/g, "$1-$2").replace(/\./g, "-").toLowerCase();
}

export function bedrockCur(r) {
  const code = String(pick(r, "line_item_product_code", "lineitem/productcode", "product_servicecode", "servicename") || "");
  if (!/bedrock/i.test(code)) return { skip: `not a Bedrock line (${code.slice(0, 30)})` };
  const ut = pick(r, "line_item_usage_type", "lineitem/usagetype", "usage_type") || "";
  const dir = direction(ut);
  if (!dir) return { skip: `usage type is not tokens (${String(ut).slice(0, 40)})` };
  const tags = tagsOf(pick(r, "resource_tags"));
  for (const [k, v] of Object.entries(r)) { const m = k.toLowerCase().match(/^resource_?tags[_/:]user[_:](.+)$/); if (m) tags[m[1]] = v; }
  const qty = Math.round((toNum(pick(r, "line_item_usage_amount", "lineitem/usageamount", "consumedquantity")) || 0) * UNIT(pick(r, "pricing_unit", "pricing/unit")));
  return tokenRec({ ts: pick(r, "line_item_usage_start_date", "lineitem/usagestartdate", "chargeperiodstart"), provider: "aws",
    model: pick(r, "product_model_id", "product_model", "product/model") || bedrockModel(ut),
    feature: featureTag(tags), customer: customerTag(tags), billed: toNum(pick(r, "line_item_unblended_cost", "lineitem/unblendedcost", "billedcost")),
    billedCur: pick(r, "line_item_currency_code", "lineitem/currencycode") || "USD", batch: /batch/i.test(ut) }, dir, qty);
}

// Bedrock model invocation logging (CloudWatch / S3 JSON lines). The prompt and answer bodies are in input.inputBodyJson
// and output.outputBodyJson; only the token counts, model id, time and requestMetadata tags are read here.
export function bedrockLog(r) {
  const input = r.input || {}, output = r.output || {}, meta = r.requestMetadata && typeof r.requestMetadata === "object" ? r.requestMetadata : {};
  const lower = Object.fromEntries(Object.entries(meta).map(([k, v]) => [k.toLowerCase(), v]));
  const cr = toInt(input.cacheReadInputTokenCount), cw = toInt(input.cacheWriteInputTokenCount);
  return rec({ ts: r.timestamp, provider: "aws", model: String(r.modelId || "").split("/").pop(),
    inTok: toInt(input.inputTokenCount) + cr + cw, outTok: toInt(output.outputTokenCount), cr, cw, req: 1,
    feature: featureTag(lower), customer: customerTag(lower) || lower.user || lower.userid });
}

// Google Cloud Billing export: SKU descriptions like "Gemini 2.5 Flash Input Text Tokens" or
// "Claude 3.5 Sonnet Output Tokens (Vertex AI)". Character-billed SKUs keep their cost but add no token counts.
export function vertexModel(sku) {
  return String(sku || "").replace(/\(.*?\)/g, " ").replace(/\b(input|output|prompt|response|completion|text|image|audio|video|tokens?|characters?|cached|cache|read|write|storage|predictions?|for|online|batch|long|short|context|vertex|ai|thinking|>|<|\d+k)\b/gi, " ")
    .trim().replace(/\s+/g, "-").replace(/\./g, "-").toLowerCase();
}

export function vertex(r) {
  const svc = String(pick(r, "service.description", "service_description", "service") || "");
  if (!/vertex|gemini|generative language/i.test(svc)) return { skip: `not a Vertex AI / Gemini line (${svc.slice(0, 30)})` };
  const sku = pick(r, "sku.description", "sku_description", "sku") || "";
  const dir = direction(sku), unit = String(pick(r, "usage.unit", "usage_unit", "usage.pricing_unit") || "");
  const tokens = /token|count|^$/i.test(unit) && !/character/i.test(sku + unit);
  const labels = tagsOf(pick(r, "labels"));
  const base = { ts: pick(r, "usage_start_time", "usage_start", "chargeperiodstart"), provider: "google", model: vertexModel(sku),
    feature: featureTag(labels), customer: customerTag(labels), billed: toNum(pick(r, "cost", "billedcost")),
    billedCur: pick(r, "currency") || "USD", batch: /batch/i.test(sku) };
  if (!dir || !tokens) return rec({ ...base, model: `${String(sku).trim().slice(0, 80)} (not tokens)`, inTok: 0, outTok: 0, req: 0 });
  return tokenRec(base, dir, Math.round(toNum(pick(r, "usage.amount", "usage_amount")) || 0));
}
