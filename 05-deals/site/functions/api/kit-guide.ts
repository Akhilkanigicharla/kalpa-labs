// GET /api/kit-guide?p=pay_…&exp=…&sig=…  → the buyer's stamped PDF guide. Only a paid order, only through a signed link
// that /api/kit hands out (valid 15 min). Bare or forged links get 403, expired ones 410 with a plain "open your page again".
import { deliveryStatus, stampedGuide } from "../../src/lib/delivery";
import { checkLink, clientIp, errorId, limited, log, retry, text, API_HEADERS } from "../../src/lib/guard";
import { envOf, type Ctx } from "./_store";
export const onRequestGet = async ({ request, env }: Ctx) => {
  const q = new URL(request.url).searchParams;
  const p = q.get("p") || "", exp = q.get("exp") || "", sig = q.get("sig") || "";
  if (p.length > 64 || exp.length > 16 || sig.length > 64) return text("Bad link", 400);
  const stop = limited([[`guide:ip:${clientIp(request)}`, 20, 600_000], [`guide:pay:${p}`, 10, 600_000]]);
  if (stop) return stop;
  const e = envOf(env);
  const ok = await checkLink("/api/kit-guide", p, exp, sig, e);
  if (ok === "expired") return text("This download link has expired. Open your thank-you page again for a fresh link.", 410);
  if (ok !== "ok") return text("Not available", 403);
  try {
    const s = await deliveryStatus(p, e);
    if (s.state !== "paid") return text("Not available", 404);
    const order = JSON.parse((await retry(() => e.store.get(`pay:${p}`)))!);
    const pdf = await stampedGuide({ kit: s.kit, tier: s.tier, email: String(order.email || "").slice(0, 254), paymentId: p });
    return new Response(pdf as unknown as BodyInit, { headers: { ...API_HEADERS, "Content-Type": "application/pdf", "Content-Disposition": `attachment; filename="${s.kit}-guide.pdf"` } });
  } catch (err) {
    const id = errorId(); log("error", "guide.failed", { errorId: id, paymentId: p, reason: err instanceof Error ? err.name : "unknown" });
    return text(`Something went wrong. Try again in a minute (error id ${id}).`, 503, { "Retry-After": "30" });
  }
};
