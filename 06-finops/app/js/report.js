// CSV exports. Usage rows use FOCUS 1.2 column names where FOCUS has one (ChargePeriodStart, BilledCost, ListCost,
// BillingCurrency, ConsumedQuantity, ConsumedUnit, ProviderName, ServiceName, ResourceName, Tags) and add token columns,
// because FOCUS has no AI token scope yet (Linux Foundation, 11 Dec 2025: AI is a future scope).
// Cells are guarded against spreadsheet formula injection: a value starting with = + - @ tab or CR gets a leading '.
export function cell(v) {
  if (v === null || v === undefined) return "";
  let s = typeof v === "number" ? (Number.isInteger(v) ? String(v) : v.toFixed(8).replace(/0+$/, "").replace(/\.$/, "")) : String(v);
  if (typeof v !== "number" && /^[=+\-@\t\r]/.test(s)) s = `'${s}`;
  return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

export const csv = (header, rows) => [header, ...rows].map((r) => r.map(cell).join(",")).join("\r\n") + "\r\n";

export const FOCUS_COLS = ["ChargePeriodStart", "ChargePeriodEnd", "ProviderName", "ServiceName", "ResourceName", "BilledCost", "ListCost",
  "BillingCurrency", "ConsumedQuantity", "ConsumedUnit", "x_InputTokens", "x_OutputTokens", "x_CacheReadTokens", "x_CacheWriteTokens",
  "x_Requests", "x_CostSource", "x_PriceKey", "Tags"];

export function focusRows(records, maskOf = (c) => c) {
  return records.map((r) => {
    const end = new Date(Date.parse(`${r.day}T00:00:00Z`) + 86400000).toISOString();
    const tags = {};
    if (r.feature) tags.feature = r.feature;
    if (r.customer) tags.customer = maskOf(r.customer);
    return [`${r.day}T00:00:00Z`, end, r.provider || "", "Generative AI", r.model, r.costSrc === "billed" ? r.cost : (r.costSrc === "list" ? r.cost : null),
      r.list ?? null, "USD", r.inTok + r.outTok, "Tokens", r.inTok, r.outTok, r.cr, r.cw, r.req, r.costSrc, r.priceKey || "", JSON.stringify(tags)];
  });
}

export function summaryRows(s, maskOf = (c) => c) {
  const out = [["section", "name", "cost_usd", "requests", "input_tokens", "output_tokens", "share"]];
  const add = (sec, list, name = (g) => g.key) => list.forEach((g) => out.push([sec, name(g), g.cost, g.req, g.inTok, g.outTok, s.total ? g.cost / s.total : 0]));
  out.push(["total", "all", s.total, s.req, s.inTok, s.outTok, 1]);
  add("model", s.byModel);
  add("feature", s.byFeature);
  add("customer", s.byCustomer, (g) => maskOf(g.key));
  s.series.forEach((d) => out.push(["day", d.day, d.cost, "", "", "", ""]));
  return out;
}
