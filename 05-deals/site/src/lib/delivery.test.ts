// A21 / K-06: kit delivery after a Razorpay payment. Fake payloads and fake secrets only.
import { describe, expect, test } from "vitest";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { handleWebhook, deliveryStatus, stampedGuide, memoryStore, PRODUCTS } from "./delivery";
import { kitBySlug } from "./kits";
import { POLL_DELAYS_MS } from "./poll";

const SECRET = "test_webhook_secret_not_real";
const COPY = { "tax-sip-2026-27:kit": "https://docs.google.com/spreadsheets/d/FAKE_TAX/copy", "gate-2027:kit": "https://docs.google.com/spreadsheets/d/FAKE_GATE_KIT/copy", "gate-2027:pro": "https://docs.google.com/spreadsheets/d/FAKE_GATE_PRO/copy" };
const env = (store = memoryStore()) => ({ RAZORPAY_WEBHOOK_SECRET: SECRET, KIT_COPY_URLS: JSON.stringify(COPY), store });

async function sign(body: string, secret = SECRET) {
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return [...new Uint8Array(await crypto.subtle.sign("HMAC", k, new TextEncoder().encode(body)))].map((b) => b.toString(16).padStart(2, "0")).join("");
}
const payment = (o: Record<string, unknown> = {}) => JSON.stringify({ entity: "event", event: "payment.captured", contains: ["payment"], created_at: 1792000000,
  payload: { payment: { entity: Object.assign({ id: "pay_TESTabcdefgh12", amount: 19900, currency: "INR", status: "captured", email: "asha@example.com", contact: "+919800000001",
    description: "Salary Tax-Regime + SIP Goal Planner 2026-27", notes: { kit: "tax-sip-2026-27", tier: "kit", age_consent: "yes" } }, o) } } });

describe("delivery", () => {
  test("rejects a missing, wrong or tampered signature, and never logs it", async () => {
    const e = env(); const body = payment();
    expect((await handleWebhook(body, "", "evt_1", e)).status).toBe(401);
    expect((await handleWebhook(body, await sign(body, "wrong"), "evt_1", e)).status).toBe(401);
    expect((await handleWebhook(body.replace("19900", "100"), await sign(body), "evt_1", e)).status).toBe(401);
    expect(await e.store.get("pay:pay_TESTabcdefgh12")).toBeNull();
  });

  test("a captured payment is logged once, even when Razorpay sends it again", async () => {
    const e = env(); const body = payment(); const sig = await sign(body);
    const r1 = await handleWebhook(body, sig, "evt_1", e); const r2 = await handleWebhook(body, sig, "evt_1", e);
    expect(r1).toMatchObject({ status: 200, result: "delivered" }); expect(r2).toMatchObject({ status: 200, result: "duplicate" });
    const order = JSON.parse((await e.store.get("pay:pay_TESTabcdefgh12"))!);
    expect(order).toMatchObject({ kit: "tax-sip-2026-27", tier: "kit", amount: 19900, email: "asha@example.com", status: "paid" });
  });

  test("the price must match: a ₹1 payment for a ₹199 kit is held for review, not delivered", async () => {
    const e = env(); const body = payment({ amount: 100 });
    const r = await handleWebhook(body, await sign(body), "evt_2", e);
    expect(r).toMatchObject({ status: 200, result: "review" });
    expect((await deliveryStatus("pay_TESTabcdefgh12", e)).state).toBe("review");
  });

  test("the product is found from notes, else from the payment page title; unknown goes to review", async () => {
    const e = env();
    const b1 = payment({ id: "pay_TESTgate000001", amount: 29900, notes: { age_consent: "I am 18 or older" }, description: "GATE 2027 Final-120-Days Tracker (Kit Pro)" });
    expect(await handleWebhook(b1, await sign(b1), "evt_3", e)).toMatchObject({ result: "delivered" });
    expect(JSON.parse((await e.store.get("pay:pay_TESTgate000001"))!)).toMatchObject({ kit: "gate-2027", tier: "pro" });
    const b2 = payment({ id: "pay_TESTmystery001", amount: 49900, notes: {}, description: "Something else" });
    expect(await handleWebhook(b2, await sign(b2), "evt_4", e)).toMatchObject({ result: "review" });
  });

  test("A175 DPDP: no '18+ or parent/guardian consents' tick means no delivery, held for review", async () => {
    const e = env();
    for (const [i, notes] of [{ kit: "tax-sip-2026-27", tier: "kit" }, { kit: "tax-sip-2026-27", tier: "kit", age_consent: "no" }, { kit: "tax-sip-2026-27", tier: "kit", age_consent: "  " }].entries()) {
      const id = `pay_TESTnotick00${i}`; const b = payment({ id, notes });
      expect(await handleWebhook(b, await sign(b), `evt_nt${i}`, e)).toMatchObject({ status: 200, result: "review" });
      expect(JSON.parse((await e.store.get(`pay:${id}`))!)).toMatchObject({ status: "review", reason: "no 18+ or parent/guardian consent" });
      expect((await deliveryStatus(id, e)).state).toBe("review");
    }
    for (const [i, v] of ["Yes", "true", "My parent/guardian is buying", "18+"].entries()) {
      const id = `pay_TESTtick000${i}`; const b = payment({ id, notes: { kit: "tax-sip-2026-27", tier: "kit", age_consent: v } });
      expect(await handleWebhook(b, await sign(b), `evt_t${i}`, e)).toMatchObject({ result: "delivered" });
    }
  });

  test("other events are acknowledged and ignored", async () => {
    const e = env(); const body = JSON.stringify({ event: "payment.failed", payload: { payment: { entity: { id: "pay_TESTfail000001" } } } });
    expect(await handleWebhook(body, await sign(body), "evt_5", e)).toMatchObject({ status: 200, result: "ignored" });
  });

  test("the success page gets the copy link only for a paid order; bad IDs and unknown IDs get nothing", async () => {
    const e = env(); const body = payment(); await handleWebhook(body, await sign(body), "evt_6", e);
    expect(await deliveryStatus("pay_TESTabcdefgh12", e)).toEqual({ state: "paid", kit: "tax-sip-2026-27", tier: "kit", copyUrl: COPY["tax-sip-2026-27:kit"], name: PRODUCTS["tax-sip-2026-27"].name });
    expect((await deliveryStatus("pay_UNKNOWN00000001", e)).state).toBe("pending");
    expect((await deliveryStatus("../etc/passwd", e)).state).toBe("invalid");
  });

  test("a review order is queued under review:<payId> so the owner can find it", async () => {
    const e = env(); const body = payment({ amount: 100 });
    await handleWebhook(body, await sign(body), "evt_rv", e);
    expect(JSON.parse((await e.store.get("review:pay_TESTabcdefgh12"))!)).toMatchObject({ reason: "amount does not match the price" });
    const ok = payment({ id: "pay_TESTfineorder1" }); await handleWebhook(ok, await sign(ok), "evt_rv2", e);
    expect(await e.store.get("review:pay_TESTfineorder1")).toBeNull();
  });

  test("early bird on: ₹99 for the ₹199 Kit is delivered; off, ₹99 goes to review", async () => {
    const eb = kitBySlug("gate-2027").tiers.find((t) => t.id === "kit")!.earlyBird!; const was = eb.active;
    const b = (id: string) => payment({ id, amount: 9900, notes: { kit: "gate-2027", tier: "kit", age_consent: "yes" } });
    try {
      eb.active = true; const e = env(); const b1 = b("pay_TESTearly00001");
      expect(await handleWebhook(b1, await sign(b1), "evt_eb1", e)).toMatchObject({ result: "delivered" });
      eb.active = false; const b2 = b("pay_TESTearly00002");
      expect(await handleWebhook(b2, await sign(b2), "evt_eb2", e)).toMatchObject({ result: "review" });
    } finally { eb.active = was; }
  });

  test("a refund closes the order, and a late or repeated captured event can't re-open it", async () => {
    const refund = (ev: string, id: string) => JSON.stringify({ event: ev, payload: { refund: { entity: { id: "rfnd_TEST0000001", payment_id: id, amount: 19900 } }, payment: { entity: { id } } } });
    const e = env(); const cap = payment(); await handleWebhook(cap, await sign(cap), "evt_r1", e);
    const r = refund("payment.refunded", "pay_TESTabcdefgh12");
    expect(await handleWebhook(r, await sign(r), "evt_r2", e)).toMatchObject({ status: 200, result: "refunded" });
    expect((await deliveryStatus("pay_TESTabcdefgh12", e)).state).toBe("refunded");
    await handleWebhook(cap, await sign(cap), "evt_r3", e); // captured sent again under a new event ID
    expect((await deliveryStatus("pay_TESTabcdefgh12", e)).state).toBe("refunded");
    // out of order: refund.processed arrives before payment.captured
    const id = "pay_TESTrefundfirst"; const r2 = refund("refund.processed", id);
    expect(await handleWebhook(r2, await sign(r2), "evt_r4", e)).toMatchObject({ result: "refunded" });
    const cap2 = payment({ id }); await handleWebhook(cap2, await sign(cap2), "evt_r5", e);
    expect((await deliveryStatus(id, e)).state).toBe("refunded");
  });

  test("a lost chargeback closes the kit like a refund, and tells the owner (17 Dec 2026 audit)", async () => {
    const said: string[] = []; const e = { ...env(), notify: async (t: string) => { said.push(t); } };
    const cap = payment(); await handleWebhook(cap, await sign(cap), "evt_d1", e);
    const d = JSON.stringify({ event: "payment.dispute.lost", payload: { dispute: { entity: { id: "disp_TEST00000001", payment_id: "pay_TESTabcdefgh12" } }, payment: { entity: { id: "pay_TESTabcdefgh12" } } } });
    expect(await handleWebhook(d, await sign(d), "evt_d2", e)).toMatchObject({ status: 200, result: "refunded" });
    expect((await deliveryStatus("pay_TESTabcdefgh12", e)).state).toBe("refunded");
    expect(said.join()).toContain("chargeback lost");
  });

  test("an order put in review alerts the owner once, without the buyer's email; a failing alert never fails the webhook", async () => {
    const said: string[] = []; const e = { ...env(), notify: async (t: string) => { said.push(t); } };
    const b = payment({ id: "pay_TESTwrongamt01", amount: 100 });
    expect(await handleWebhook(b, await sign(b), "evt_a1", e)).toMatchObject({ result: "review" });
    await handleWebhook(b, await sign(b), "evt_a1", e); // Razorpay retries the same event
    expect(said).toHaveLength(1);
    expect(said[0]).toContain("pay_TESTwrongamt01"); expect(said[0]).toContain("amount does not match"); expect(said[0]).not.toContain("@");
    const ok = payment(); const quiet: string[] = [];
    await handleWebhook(ok, await sign(ok), "evt_a2", { ...env(), notify: async (t: string) => { quiet.push(t); } });
    expect(quiet).toEqual([]); // a normal delivered order sends nothing
    const broken = { ...env(), notify: async () => { throw new Error("telegram down"); } };
    const b2 = payment({ id: "pay_TESTwrongamt02", amount: 100 });
    expect(await handleWebhook(b2, await sign(b2), "evt_a3", broken)).toMatchObject({ status: 200, result: "review" });
  });

  test("a paid kit with no copy link set still confirms (PDF works) and is queued for review", async () => {
    const e = env(); const b = payment({ id: "pay_TESTupscpro001", amount: 29900, notes: { kit: "upsc-2027", tier: "pro", age_consent: "yes" } });
    expect(await handleWebhook(b, await sign(b), "evt_nc", e)).toMatchObject({ result: "delivered" });
    expect(await deliveryStatus("pay_TESTupscpro001", e)).toMatchObject({ state: "paid", copyUrl: null });
    expect(JSON.parse((await e.store.get("review:pay_TESTupscpro001"))!).reason).toMatch(/no copy link/);
  });

  test("the order keeps the kit name, so a kit later removed from the site still shows its name", async () => {
    const e = env(); const body = payment(); await handleWebhook(body, await sign(body), "evt_nm", e);
    expect(JSON.parse((await e.store.get("pay:pay_TESTabcdefgh12"))!).name).toBe(PRODUCTS["tax-sip-2026-27"].name);
    await e.store.put("pay:pay_TESTretired0001", JSON.stringify({ paymentId: "pay_TESTretired0001", kit: "old-kit-2025", tier: "kit", name: "Old Kit 2025", status: "paid" }));
    expect(await deliveryStatus("pay_TESTretired0001", e)).toMatchObject({ state: "paid", name: "Old Kit 2025", copyUrl: null });
  });

  test("every priced kit:tier is in the runbook's KIT_COPY_URLS list", () => {
    const runbook = readFileSync(fileURLToPath(new URL("../../../../03-kits/delivery.md", import.meta.url)), "utf8");
    const keys = [...(/`KIT_COPY_URLS` = `([^`]*)`/.exec(runbook)?.[1] ?? "").matchAll(/"([\w-]+:\w+)"/g)].map((m) => m[1]);
    for (const [slug, p] of Object.entries(PRODUCTS)) for (const tier of Object.keys(p.tiers)) expect(keys).toContain(`${slug}:${tier}`);
  });

  test("the thank-you page keeps polling for at least 3 minutes (KV can cache a not-found read ~60 s), 3 s then 10 s", () => {
    expect(POLL_DELAYS_MS.reduce((a, b) => a + b, 0)).toBeGreaterThanOrEqual(180000);
    expect(POLL_DELAYS_MS[0]).toBe(3000); expect(POLL_DELAYS_MS.at(-1)).toBe(10000);
    expect(POLL_DELAYS_MS.every((d, i) => i === 0 || d >= POLL_DELAYS_MS[i - 1])).toBe(true);
  });

  test("the guide PDF is stamped with the buyer's email and payment ID on every page", async () => {
    const pdf = await stampedGuide({ kit: "gate-2027", tier: "pro", email: "asha@example.com", paymentId: "pay_TESTgate000001" });
    expect(new TextDecoder().decode(pdf.slice(0, 5))).toBe("%PDF-");
    let text = "";
    try { const d = mkdtempSync(join(tmpdir(), "kit-")); const f = join(d, "g.pdf"); writeFileSync(f, pdf); text = execFileSync("pdftotext", ["-layout", f, "-"], { encoding: "utf8" }); }
    catch { return; } // pdftotext not installed: the %PDF header check above still ran
    const pages = text.split("\f").filter((p) => p.trim());
    expect(pages.length).toBeGreaterThanOrEqual(2);
    for (const p of pages) { expect(p).toContain("asha@example.com"); expect(p).toContain("pay_TESTgate000001"); }
    expect(text).toContain("GATE 2027"); expect(text).not.toMatch(/guarantee/i);
  });
});
