// Parsers for usage exports from model APIs and gateways: OpenAI, Anthropic, OpenRouter, LiteLLM, Langfuse and the generic
// CSV. Each maps one source row to one usage record (or null to skip with a reason). Only whitelisted metadata fields are
// read; prompt and completion text are never copied into a record (the PII scan reads them separately and keeps counts).
// Field names follow the providers' public docs (OpenAI GET /v1/organization/usage/completions, Anthropic
// /v1/organizations/usage_report/messages, OpenRouter /api/v1/generation, LiteLLM_SpendLogs, Langfuse /api/public/observations).
import { pick, toInt, toNum, toBool, toIso, maybeJson } from "./csv.js";
import { provider } from "./canon.js";

// A usage record. inTok includes cache reads and writes (as OTel gen_ai.usage.input_tokens does).
export function rec(f) {
  const r = {
    ts: toIso(f.ts), provider: provider(f.provider), model: String(f.model || "").trim().slice(0, 120),
    inTok: f.inTok || 0, outTok: f.outTok || 0, cr: f.cr || 0, cw: f.cw || 0,
    req: f.req === undefined ? 1 : f.req, customer: clip(f.customer), feature: clip(f.feature),
    batch: !!f.batch, cacheHit: !!f.cacheHit, billed: f.billed ?? null, billedCur: f.billedCur || "USD",
  };
  r.day = r.ts.slice(0, 10);
  if (r.cr + r.cw > r.inTok) r.inTok = r.cr + r.cw + r.inTok;   // sources that report input without the cached part
  return r;
}

const clip = (v) => (v === undefined || v === null || String(v).trim() === "" ? null : String(v).trim().slice(0, 120));

function split(model, prov) {
  const m = String(model || "").trim();
  if (!prov && m.includes("/")) return [m.split("/")[0], m.slice(m.indexOf("/") + 1)];
  if (!prov) {
    const l = m.toLowerCase();
    if (/^(gpt-|o\d|text-embedding|chatgpt)/.test(l)) return ["openai", m];
    if (l.startsWith("claude")) return ["anthropic", m];
    if (/^(gemini|gemma)/.test(l)) return ["google", m];
  }
  return [prov || "", m];
}

export const openai = (r) => rec({
  ts: pick(r, "start_time_iso", "__bucket_time", "start_time", "date", "timestamp"), provider: "openai",
  model: pick(r, "model", "model_name", "snapshot_id"),
  inTok: toInt(pick(r, "input_tokens", "n_context_tokens_total", "prompt_tokens")),
  outTok: toInt(pick(r, "output_tokens", "n_generated_tokens_total", "completion_tokens")),
  cr: toInt(pick(r, "input_cached_tokens", "cached_tokens")),
  req: toInt(pick(r, "num_model_requests", "n_requests", "requests") ?? 1),
  feature: pick(r, "project_name", "project_id", "api_key_name", "api_key_id"),
  customer: pick(r, "user_id", "customer_id", "end_user"), batch: toBool(pick(r, "batch")),
});

export function anthropic(r) {
  const cc = r.cache_creation && typeof r.cache_creation === "object" ? r.cache_creation : {};
  const cw = toInt(cc.ephemeral_5m_input_tokens) + toInt(cc.ephemeral_1h_input_tokens)
    + toInt(pick(r, "cache_creation_ephemeral_5m_input_tokens")) + toInt(pick(r, "cache_creation_ephemeral_1h_input_tokens"))
    + toInt(pick(r, "cache_creation_input_tokens"));
  const cr = toInt(pick(r, "cache_read_input_tokens"));
  return rec({
    ts: pick(r, "starting_at", "__bucket_time", "usage_date_utc", "date"), provider: "anthropic", model: pick(r, "model"),
    inTok: toInt(pick(r, "uncached_input_tokens", "input_tokens")) + cr + cw, outTok: toInt(pick(r, "output_tokens")), cr, cw,
    req: toInt(pick(r, "requests") ?? 1), feature: pick(r, "workspace_name", "workspace_id", "api_key_name", "api_key_id"),
    batch: String(pick(r, "service_tier") || "").toLowerCase() === "batch",
  });
}

// Anthropic Console CSV, long form: one row per (date, model, workspace, token_type). Grouped back into one record.
export function anthropicLong(rows) {
  const groups = new Map(), skipped = [];
  rows.forEach((r, i) => {
    const tt = String(pick(r, "token_type") || "").toLowerCase();
    const key = [pick(r, "usage_date_utc", "date", "starting_at"), pick(r, "model"), pick(r, "workspace", "workspace_name") || "",
      pick(r, "api_key", "api_key_name") || ""].join("\u0000");
    let g = groups.get(key);
    if (!g) groups.set(key, (g = { row: r, unc: 0, cr: 0, cw: 0, out: 0 }));
    const n = toInt(pick(r, "usage", "tokens", "token_count", "value"));
    if (tt.includes("cache_read")) g.cr += n;
    else if (tt.includes("cache_creation") || tt.includes("cache_write")) g.cw += n;
    else if (tt.includes("output")) g.out += n;
    else if (tt.includes("input")) g.unc += n;
    else skipped.push([i + 1, `unknown token_type "${tt.slice(0, 30)}"`]);
  });
  const records = [...groups.values()].map((g) => rec({
    ts: pick(g.row, "usage_date_utc", "date", "starting_at"), provider: "anthropic", model: pick(g.row, "model"),
    inTok: g.unc + g.cr + g.cw, outTok: g.out, cr: g.cr, cw: g.cw, req: 0,
    feature: pick(g.row, "workspace", "workspace_name") || pick(g.row, "api_key", "api_key_name") }));
  return { records, skipped };
}

export function openrouter(r) {
  const [p, m] = split(pick(r, "model", "model_permaslug"), "");
  return rec({
    ts: pick(r, "created_at", "createdat", "timestamp", "date"), provider: "openrouter", model: `${p ? p + "/" : ""}${m}`,
    inTok: toInt(pick(r, "native_tokens_prompt", "tokens_prompt", "prompt_tokens")),
    outTok: toInt(pick(r, "native_tokens_completion", "tokens_completion", "completion_tokens")),
    cr: toInt(pick(r, "native_tokens_cached", "tokens_cached", "cached_tokens")),
    req: 1, feature: pick(r, "app_name", "app", "origin", "api_key_name"), customer: pick(r, "user", "external_user"),
    billed: toNum(pick(r, "total_cost", "cost", "usage", "cost_usd")),
  });
}

export function litellm(r) {
  const meta = maybeJson(r.metadata) || {}, tags = maybeJson(r.request_tags) || [];
  const tag = Array.isArray(tags) ? tags.find((t) => typeof t === "string" && t.startsWith("feature:")) : null;
  const usage = meta.usage_object && typeof meta.usage_object === "object" ? meta.usage_object : {};
  const [p, m] = split(pick(r, "model", "model_group"), pick(r, "custom_llm_provider"));
  return rec({
    ts: pick(r, "startTime", "start_time"), provider: p, model: m,
    inTok: toInt(pick(r, "prompt_tokens")), outTok: toInt(pick(r, "completion_tokens")),
    cr: toInt((usage.prompt_tokens_details || {}).cached_tokens || usage.cache_read_input_tokens),
    cw: toInt(usage.cache_creation_input_tokens),
    feature: tag ? tag.slice(8) : (Array.isArray(tags) && typeof tags[0] === "string" ? tags[0] : meta.feature),
    customer: pick(r, "end_user", "user") || meta.customer_id || meta.user_api_key_end_user_id,
    cacheHit: toBool(pick(r, "cache_hit")), billed: toNum(pick(r, "spend")),
  });
}

export function langfuse(r) {
  if (String(r.type || "GENERATION").toUpperCase() !== "GENERATION") return { skip: `not a generation (${String(r.type).slice(0, 20)})` };
  const ud = maybeJson(r.usageDetails) || maybeJson(r.usage) || {};
  let cr = 0, cw = 0;
  for (const [k, v] of Object.entries(ud)) {
    if (/cache_read|cached/.test(k)) cr += toInt(v);
    else if (/cache_creation|cache_write/.test(k)) cw += toInt(v);
  }
  const meta = maybeJson(r.metadata) || {}, cost = maybeJson(r.costDetails);
  const [p, m] = split(pick(r, "model", "providedModelName"), meta.provider || meta.ls_provider);
  return rec({
    ts: pick(r, "startTime", "start_time", "timestamp"), provider: p, model: m,
    inTok: toInt(ud.input ?? ud.promptTokens ?? 0) + cr + cw, outTok: toInt(ud.output ?? ud.completionTokens ?? 0), cr, cw,
    customer: r.userId || meta.customer_id, feature: meta.feature || r.name || r.traceName,
    billed: cost ? toNum(cost.total) : toNum(r.calculatedTotalCost),
  });
}

export function generic(r) {
  const [p, m] = split(pick(r, "model", "gen_ai.request.model", "gen_ai.response.model"), pick(r, "provider", "gen_ai.provider.name", "gen_ai.system"));
  return rec({
    ts: pick(r, "ts", "timestamp", "time", "date", "created_at"), provider: p, model: m,
    inTok: toInt(pick(r, "input_tokens", "prompt_tokens", "gen_ai.usage.input_tokens")),
    outTok: toInt(pick(r, "output_tokens", "completion_tokens", "gen_ai.usage.output_tokens")),
    cr: toInt(pick(r, "cache_read_tokens", "cached_tokens", "gen_ai.usage.cache_read.input_tokens")),
    cw: toInt(pick(r, "cache_write_tokens", "gen_ai.usage.cache_creation.input_tokens")),
    req: toInt(pick(r, "requests") ?? 1), customer: pick(r, "customer", "customer_id", "user", "tenant", "user_id"),
    feature: pick(r, "feature", "tag", "endpoint", "route"), batch: toBool(pick(r, "batch")),
    billed: toNum(pick(r, "cost_usd", "cost", "spend")),
  });
}
