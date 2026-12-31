// The small parts every payment endpoint answers and logs with (moved out of pay-core.mjs, which still hands them on).

// In: a status code and any object. Out: a JSON Response nobody may cache.
export const json = (status, obj) => new Response(JSON.stringify(obj), {
  status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", "x-content-type-options": "nosniff" } });

// In: a request. Out: the object in its JSON body (2,000 characters at most), or null.
export async function readJson(req) {
  if (!(req.headers.get("content-type") || "").includes("application/json")) return null;
  const t = await req.text();
  if (t.length > 2000) return null;
  try { const v = JSON.parse(t); return v && typeof v === "object" ? v : null; } catch { return null; /* text that is not JSON counts as nothing */ }
}

// One JSON line per checkout event, for the Netlify function log: no email, phone or card, only what links a payment to an unlock.
export function log(evt, f = {}) {
  console.log(JSON.stringify({ evt, item: f.item || null, pid: f.pid || null, status: f.status ?? null }));
}

// In: milliseconds. Out: the day in UTC, like "2026-12-31".
export const day = (ms) => new Date(ms).toISOString().slice(0, 10);
