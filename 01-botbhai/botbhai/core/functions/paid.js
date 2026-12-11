// A122 "Paid" button: the owner marks a booking paid (cash/UPI) on the dashboard; the A121 receipt takes the next number
// from this shop's own series and goes to the customer who booked, and to nobody else.
//
//   GET  /.netlify/functions/paid                                   → { gst }  (the shop's receipt settings, for Setup)
//   POST /.netlify/functions/paid { action: "paid", booking_id, method: "cash"|"upi", amount? }  (amount in rupees)
//        → { serial, total, sent, reason?, text }   sent = WhatsApp delivered; otherwise the page shows the text to share
//   POST /.netlify/functions/paid { action: "gst", gst: { mode, gstin?, state?, sac?, rate?, price_includes_gst?, prefix? } }
//
// Auth: header Authorization: Bearer <dashboard_token> (same key as the dashboard + inbox). Same-site only (no CORS).
// WhatsApp rules: free text only inside 24 h of the customer's last message, never to someone who replied STOP,
// never to a website-chat visitor (no number). A second tap returns the same receipt number and sends nothing.
const L = require("./_lib.js");
const R = require("../receipt.js");

const HOUR = 3.6e6;
const ID = /^[\w-]{1,64}$/;
const MAX_RUPEES = 1000000; // ₹10 lakh: a typo guard, not a business limit
const HEAD = { // first line in the customer's language (K269 draft, checked by Claude); the GST fields stay in English
  en: "Payment received, thank you!", te: "చెల్లింపు అందింది, ధన్యవాదాలు!", hi: "भुगतान मिल गया, धन्यवाद!",
  tg: "Payment andindi, thank you!", hg: "Payment mil gaya, shukriya!",
};

function cleanGst(g) {
  if (!g || typeof g !== "object") throw new Error("send the GST settings");
  const out = { mode: String(g.mode || "none") };
  if (!["none", "composition", "regular"].includes(out.mode)) throw new Error("GST type must be none, composition or regular");
  const prefix = String(g.prefix || "").toUpperCase().replace(/[^A-Z]/g, "");
  if (g.prefix != null && g.prefix !== "" && (prefix.length < 2 || prefix.length > 4)) throw new Error("receipt letters: 2 to 4 letters, e.g. GS");
  if (prefix) out.prefix = prefix;
  if (out.mode !== "none") out.gstin = String(g.gstin || "").trim().toUpperCase();
  if (g.state) out.state = String(g.state).trim().slice(0, 40);
  if (out.mode === "regular") {
    out.sac = String(g.sac || "").trim();
    if (!/^\d{4,8}$/.test(out.sac)) throw new Error("SAC code: 4 to 8 digits (salons use 999721 or 999722; ask your CA)");
    out.rate = Number(g.rate);
    if (![5, 12, 18, 28].includes(out.rate)) throw new Error("GST rate: 5, 12, 18 or 28");
    out.price_includes_gst = g.price_includes_gst !== false;
  }
  R.makeReceipt({ business: "x", gst: out }, { items: [{ name: "check", amount: 1 }] }, { n: 1 }); // throws the plain reason
  return out;
}

function priceFor(cfg, service) {
  const name = String(service || "").trim().toLowerCase();
  const hit = (cfg.catalog || []).find((c) => String(c.name || "").trim().toLowerCase() === name);
  const p = hit ? R.priceToPaise(hit.price) : null;
  return p && !/from|onwards|\+|–|-\s*₹/i.test(String(hit.price)) ? p : null; // "from ₹15,000" is a range, ask the owner
}

exports.handler = async (event) => {
  const method = event.httpMethod || "GET";
  if (method !== "GET" && method !== "POST") return L.json(405, { error: "method" }, false);
  const ip = (event.headers && (event.headers["x-nf-client-connection-ip"] || String(event.headers["x-forwarded-for"] || "").split(",")[0].trim())) || "unknown";
  if (!(await L.rateHit(`paid:ip:${ip}`, 600, 300))) return L.json(429, { error: "slow down" }, false);
  const auth = (event.headers && (event.headers.authorization || event.headers.Authorization)) || "";
  const token = (auth.match(/^Bearer\s+([a-f0-9-]{36})$/i) || [])[1] || "";
  if (!token) return L.json(401, { error: "invalid token" }, false);
  const [client] = await L.db(`clients?dashboard_key_hash=eq.${L.keyHash(token.toLowerCase())}&active=eq.true&select=id,name,phone_number_id,config&limit=1`);
  if (!client) return L.json(401, { error: "invalid token" }, false);
  const cfg = Object.assign({ business: client.name }, client.config || {});
  if (method === "GET") return L.json(200, { gst: cfg.gst || { mode: "none" } }, false);

  if (String(event.body || "").length > 4096) return L.json(413, { error: "too big" }, false);
  let input; try { input = JSON.parse(event.body || "{}"); } catch { return L.json(400, { error: "bad json" }, false); }
  if (!input || typeof input !== "object") return L.json(400, { error: "bad json" }, false);

  if (input.action === "gst") {
    let gst; try { gst = cleanGst(input.gst); } catch (e) { return L.json(400, { error: "gst", message: e.message }, false); }
    await L.db(`clients?id=eq.${client.id}`, { method: "PATCH", prefer: "return=minimal", body: { config: Object.assign({}, client.config || {}, { gst }) } });
    return L.json(200, { gst }, false);
  }
  if (input.action !== "paid") return L.json(400, { error: "action must be paid or gst" }, false);

  const bookingId = String(input.booking_id || "");
  if (!ID.test(bookingId)) return L.json(400, { error: "booking_id" }, false);
  const how = input.method;
  if (how !== "cash" && how !== "upi") return L.json(400, { error: "method", message: "Choose cash or UPI." }, false);
  const [b] = await L.db(`bookings?id=eq.${L.enc(bookingId)}&client_id=eq.${client.id}&select=id,contact,name,service,status,paid_at&limit=1`);
  if (!b) return L.json(404, { error: "not_found" }, false);

  let amount = null;
  if (input.amount != null && input.amount !== "") {
    const a = Number(input.amount);
    if (!(a > 0 && a <= MAX_RUPEES) || Math.round(a * 100) !== a * 100) return L.json(400, { error: "amount", message: "Type the amount in rupees, e.g. 250." }, false);
    amount = Math.round(a * 100);
  } else amount = priceFor(cfg, b.service);
  if (!amount && !b.paid_at) return L.json(400, { error: "amount", message: "No fixed price for this service. Type the amount paid." }, false);

  const sale = (paise) => ({ customer: b.name || "Customer", items: [{ name: b.service || "Visit", amount: paise / 100 }] });
  try { R.makeReceipt(cfg, sale(amount || 100), { n: 1 }); } // check settings before a number is used
  catch (e) { return L.json(400, { error: "gst", message: `Fix your receipt settings in Setup: ${e.message}` }, false); }

  const now = new Date();
  const res = await L.db("rpc/mark_paid", { method: "POST", body: { p_client: client.id, p_booking: b.id, p_method: how, p_amount: amount || 1, p_fy: R.fyOf(new Date(now.getTime() + 330 * 60000)) } });
  if (!res || res.error) {
    const why = (res && res.error) || "failed";
    return L.json(why === "not_found" ? 404 : 409, { error: why, message: why === "not_payable" ? "This booking was cancelled or moved, so it can't be marked paid." : "Couldn't save. Try again." }, false);
  }
  const paidAt = new Date(new Date(res.paid_at).getTime() + 330 * 60000); // receipt date in IST
  const r = R.makeReceipt(cfg, sale(Number(res.amount_paise)), { n: res.n, date: paidAt });
  const body = { serial: r.serial, total: r.total, method: res.method, already: !res.fresh, sent: false };

  const [s] = await L.db(`sessions?client_id=eq.${client.id}&contact=eq.${L.enc(b.contact)}&select=state,last_inbound_at&limit=1`);
  const lang = (s && s.state && HEAD[s.state.lang]) ? s.state.lang : "en";
  const text = `${HEAD[lang]}\n\n${R.receiptText(r)}`;
  body.text = text;
  if (!res.fresh) return L.json(200, Object.assign(body, { reason: "already" }), false); // never a second receipt

  const isWa = /^\d{8,15}$/.test(b.contact);
  const open = s && s.last_inbound_at && now.getTime() - new Date(s.last_inbound_at).getTime() < 24 * HOUR;
  const reason = !isWa ? "web_visitor" : s && s.state && s.state.optedOut ? "opted_out" : !open ? "outside_24h" : !client.phone_number_id ? "no_number" : null;
  if (!reason) {
    try {
      await L.sendText(client.phone_number_id, b.contact, text);
      body.sent = true; // it went out: a failed inbox log below must not show "not sent" (the owner would send it again)
      await L.db("messages", { method: "POST", prefer: "return=minimal", body: { client_id: client.id, contact: b.contact, direction: "out", author: "staff", body: text } }).catch((e) => console.error("paid log", e.message.slice(0, 80)));
    } catch (e) {
      body.reason = /131047|Re-engagement/.test(e.message) ? "outside_24h" : "send_failed";
      if (body.reason === "send_failed") { console.error("paid send", e.message.slice(0, 120)); await L.opsAlert("paid", e); }
    }
  } else body.reason = reason;
  return L.json(200, body, false);
};
exports._test = { cleanGst, priceFor };
