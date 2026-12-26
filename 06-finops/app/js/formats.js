// Which export is this file, and turn its rows into usage records. Every input row ends as a record, a skip with a
// reason, or (Anthropic long form) merged into a record, so the app can say "no rows lost" and show what it skipped.
import * as api from "./formats-api.js";
import * as cloud from "./formats-cloud.js";

export const FORMATS = {
  openai: { label: "OpenAI usage", parse: api.openai },
  anthropic: { label: "Anthropic usage", parse: api.anthropic },
  "anthropic-long": { label: "Anthropic Console CSV", all: api.anthropicLong },
  azure: { label: "Azure OpenAI cost export", parse: cloud.azure },
  "bedrock-cur": { label: "AWS Bedrock (Cost and Usage Report)", parse: cloud.bedrockCur },
  "bedrock-log": { label: "AWS Bedrock invocation logs", parse: cloud.bedrockLog },
  vertex: { label: "Google Vertex AI / Gemini billing export", parse: cloud.vertex },
  openrouter: { label: "OpenRouter activity", parse: api.openrouter },
  litellm: { label: "LiteLLM spend logs", parse: api.litellm },
  langfuse: { label: "Langfuse observations", parse: api.langfuse },
  generic: { label: "Generic usage CSV/JSON", parse: api.generic },
};

export function detect(rows) {
  const first = rows.find((r) => r && typeof r === "object");
  if (!first) return "generic";
  const k = new Set(Object.keys(first).map((x) => x.toLowerCase()));
  const has = (...names) => names.some((n) => k.has(n));
  if (has("metercategory", "meter_category") || (has("metername") && has("costinbillingcurrency"))) return "azure";
  if (has("line_item_product_code", "lineitem/productcode", "line_item_usage_type")) return "bedrock-cur";
  if (has("modelid") && (has("input") || has("output")) && has("timestamp")) return "bedrock-log";
  if (has("service.description", "sku.description", "service_description") || (has("sku") && has("usage_start_time"))) return "vertex";
  if (has("spend", "custom_llm_provider", "request_tags") && has("prompt_tokens", "model")) return "litellm";
  if (has("usagedetails", "traceid", "calculatedtotalcost") || (has("type") && has("starttime"))) return "langfuse";
  if (has("token_type")) return "anthropic-long";
  if (has("uncached_input_tokens", "cache_read_input_tokens", "cache_creation")) return "anthropic";
  if (has("tokens_prompt", "native_tokens_prompt", "generation_id")) return "openrouter";
  if (has("num_model_requests", "input_cached_tokens") || String(first.object || "").startsWith("organization.usage")) return "openai";
  return "generic";
}

// rows -> {format, label, records, skipped:[[row, reason]], merged}
export function toRecords(rows, format = detect(rows)) {
  const f = FORMATS[format] || FORMATS.generic;
  const out = { format, label: f.label, records: [], skipped: [], merged: 0 };
  if (f.all) {
    const r = f.all(rows);
    out.records = r.records.filter((x) => usable(x, out.skipped, 0));
    out.skipped.push(...r.skipped);
    out.merged = rows.length - r.skipped.length - r.records.length;
    return out;
  }
  for (let i = 0; i < rows.length; i++) {
    let x;
    try { x = f.parse(rows[i]); } catch (e) { out.skipped.push([i + 1, `unreadable: ${String(e.message || e).slice(0, 80)}`]); continue; }
    if (!x) { out.skipped.push([i + 1, "empty row"]); continue; }
    if (x.skip) { out.skipped.push([i + 1, x.skip]); continue; }
    x.row = i + 1;
    if (usable(x, out.skipped, i + 1)) out.records.push(x);
  }
  return out;
}

function usable(x, skipped, row) {
  if (!x.model && !(x.billed > 0)) { skipped.push([row, "no model"]); return false; }
  if (!x.inTok && !x.outTok && !x.req && !x.billed) { skipped.push([row, "zero usage"]); return false; }
  return true;
}
