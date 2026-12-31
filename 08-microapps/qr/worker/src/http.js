// Responses, security headers, CORS and safe JSON body reading for the Kalpa QR Worker.
const SEC = {
  "Strict-Transport-Security": "max-age=63072000; includeSubDomains; preload",
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "no-referrer",
  "Permissions-Policy": "camera=(), microphone=(), geolocation=(), interest-cohort=()",
  "X-Frame-Options": "DENY",
  "Cross-Origin-Resource-Policy": "same-site",
};
const API_CSP = "default-src 'none'; frame-ancestors 'none'";
const PAGE_CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src data:; frame-ancestors 'none'";

export function cors(req, env) {
  const origin = req.headers.get("Origin");
  if (!origin || origin !== env.APP_ORIGIN) return {};
  return {
    "Access-Control-Allow-Origin": origin,
    "Access-Control-Allow-Methods": "GET, POST, PATCH, DELETE, OPTIONS",
    "Access-Control-Allow-Headers": "Authorization, Content-Type",
    "Access-Control-Max-Age": "600",
    Vary: "Origin",
  };
}

export function json(status, body, extra = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", "Content-Security-Policy": API_CSP, ...SEC, ...extra },
  });
}

export function page(status, html, extra = {}) {
  return new Response(html, {
    status,
    headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store", "Content-Security-Policy": PAGE_CSP, ...SEC, ...extra },
  });
}

export function redirect(to) {
  // private + no-store: an edit takes effect on the very next scan, and every scan reaches us to be counted.
  return new Response(null, { status: 302, headers: { Location: to, "Cache-Control": "private, no-store", ...SEC } });
}

export function text(body, status = 200) {
  return new Response(body, { status, headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "public, max-age=3600", ...SEC } });
}

export function csv(name, text, extra = {}) {
  return new Response(text, {
    status: 200,
    headers: { "Content-Type": "text/csv; charset=utf-8", "Content-Disposition": `attachment; filename="${name}"`, "Cache-Control": "no-store", ...SEC, ...extra },
  });
}

export class HttpError extends Error {
  constructor(status, code, message) { super(message); this.status = status; this.code = code; }
}

// Reads a JSON object body: checks type and size first, never trusts Content-Length alone, keeps only plain fields.
export async function readJson(req, max = 16_384) {
  const type = req.headers.get("Content-Type") || "";
  if (!type.toLowerCase().startsWith("application/json")) throw new HttpError(415, "bad_type", "Send JSON (Content-Type: application/json).");
  if (Number(req.headers.get("Content-Length") || 0) > max * 4) throw new HttpError(413, "too_big", "That request is too big.");
  const text = await req.text();
  if (text.length > max) throw new HttpError(413, "too_big", "That request is too big.");
  let body;
  try { body = JSON.parse(text); } catch { throw new HttpError(400, "bad_json", "That isn't valid JSON."); }
  if (!body || typeof body !== "object" || Array.isArray(body)) throw new HttpError(400, "bad_json", "Send a JSON object.");
  return Object.assign(Object.create(null), body);
}

export function bearer(req) {
  const h = req.headers.get("Authorization") || "";
  const m = /^Bearer (kq_[A-Za-z0-9]{32})$/.exec(h.trim());
  return m ? m[1] : null;
}

export function log(evt, fields = {}) {
  console.log(JSON.stringify({ t: new Date().toISOString(), evt, ...fields }));
}
