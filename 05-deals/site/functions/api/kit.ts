// GET /api/kit?p=pay_…  → { state: pending | review | paid | invalid, copyUrl?, guideUrl? }  (the thank-you page polls this every 3 s)
import { deliveryStatus } from "../../src/lib/delivery";
import { API_HEADERS, clientIp, errorId, limited, log } from "../../src/lib/guard";
import { envOf, type Ctx } from "./_store";
export const onRequestGet = async ({ request, env }: Ctx) => {
  const p = new URL(request.url).searchParams.get("p") || "";
  if (p.length > 64) return Response.json({ state: "invalid" }, { status: 400, headers: API_HEADERS });
  const stop = limited([[`kit:ip:${clientIp(request)}`, 60, 60_000], [`kit:pay:${p}`, 40, 60_000]]);
  if (stop) return stop;
  try {
    return Response.json(await deliveryStatus(p, envOf(env)), { headers: API_HEADERS });
  } catch (e) {
    const id = errorId(); log("error", "kit.status_failed", { errorId: id, paymentId: p, reason: e instanceof Error ? e.name : "unknown" });
    return Response.json({ state: "pending", errorId: id }, { status: 503, headers: { ...API_HEADERS, "Retry-After": "5" } }); // page keeps polling
  }
};
