// v2.9: Tab Lifeboat Pro through Kalpa's app checkout (lib/apppay.ts, lib/apppay-bg.ts). The server is faked.
import { describe, expect, it } from "vitest";
import { appOk, appState, itemFor, kindOf, payUrl, restore, validUnlock, type AppPro } from "../lib/apppay";
import { appDaily, appHandoff, appPro, appRestore, appStatus } from "../lib/apppay-bg";

const NOW = Date.UTC(2026, 11, 24), DAY = 864e5;
const SIG = "a".repeat(64);
const year = { item: "tab-lifeboat", pid: "pay_TLB12345", exp: NOW + 365 * DAY, sig: SIG };
const life = { item: "tab-lifeboat-life", pid: "pay_TLB99999", exp: 0, sig: SIG };
function store(init: Record<string, unknown> = {}) {
  const m: Record<string, unknown> = { ...init };
  return { m, get: async (k: string) => (k in m ? { [k]: m[k] } : {}), set: async (o: Record<string, unknown>) => { Object.assign(m, o); }, remove: async (k: string) => { delete m[k]; } };
}
function server(answers: Record<string, (b: Record<string, unknown>) => [number, unknown]>) {
  const calls: { path: string; body: Record<string, unknown> }[] = [];
  const f = (async (url: string, init: RequestInit) => {
    const path = new URL(url).pathname, body = JSON.parse(String(init.body)); calls.push({ path, body });
    const [status, j] = (answers[path] ?? (() => [404, {}]))(body);
    return new Response(JSON.stringify(j), { status });
  }) as unknown as typeof fetch;
  return { f, calls };
}

describe("app checkout: offers", () => {
  it("the currency shown is the currency charged: rupees, euros or dollars", () => {
    expect(itemFor("year", "inr")).toBe("tlb-year-in"); expect(itemFor("lifetime", "eur")).toBe("tlb-lifetime-eu"); expect(itemFor("month", "usd")).toBe("tlb-month-intl");
    expect(payUrl("year", "inr")).toBe("https://kalpalabs.dpdns.org/apps/pay/tlb-year-in/");
  });
  it("only a well-formed Tab Lifeboat unlock is accepted", () => {
    expect(validUnlock(year)).toBe(true); expect(validUnlock(life)).toBe(true);
    for (const bad of [{ ...year, item: "chatvault" }, { ...year, exp: 0 }, { ...life, exp: NOW }, { ...year, sig: "x" }, { ...year, pid: "order_1" }, null, "x"]) expect(validUnlock(bad)).toBe(false);
  });
  it("plan names, end dates and the 7 days offline", () => {
    expect(kindOf(year, NOW)).toBe("year"); expect(kindOf({ ...year, exp: NOW + 30 * DAY }, NOW)).toBe("month"); expect(kindOf(life, NOW)).toBe("lifetime");
    const r: AppPro = { unlock: year, checkedAt: NOW, ok: true, kind: "year" };
    expect(appOk(r, NOW)).toBe(true); expect(appOk(r, NOW + 8 * DAY)).toBe(false); expect(appOk({ ...r, ok: false }, NOW)).toBe(false);
    expect(appOk(r, year.exp + 1)).toBe(false);
    expect(appState(r, NOW)).toMatchObject({ phase: "active", endsAt: year.exp, app: true });
    expect(appState(r, year.exp - DAY)?.phase).toBe("soon"); expect(appState(r, year.exp + 1)?.phase).toBe("ended");
    expect(appState({ unlock: life, checkedAt: NOW, ok: true, kind: "lifetime" }, NOW)?.phase).toBe("lifetime");
  });
});

describe("app checkout: paste a payment ID", () => {
  it("a yearly payment turns Pro on; a lifetime payment is found under the lifetime name", async () => {
    const s = server({ "/apps/api/restore": (b) => (b.unlocks === "tab-lifeboat-life" ? [200, { unlock: life }] : [409, { error: "not this app" }]) });
    const r = await restore(" pay_TLB99999 ", s.f, NOW);
    expect(r.ok && r.record.kind).toBe("lifetime");
    expect(s.calls.map((c) => c.body)).toEqual([{ payment_id: "pay_TLB99999", unlocks: "tab-lifeboat" }, { payment_id: "pay_TLB99999", unlocks: "tab-lifeboat-life" }]);
  });
  it("sends nothing for a malformed ID, and says plainly when the server can't be reached", async () => {
    const s = server({});
    expect((await restore("hello", s.f, NOW)).ok).toBe(false); expect(s.calls.length).toBe(0);
    const down = (async () => { throw new Error("offline"); }) as unknown as typeof fetch;
    const r = await restore("pay_TLB12345", down, NOW);
    expect(!r.ok && r.message).toMatch(/Nothing you saved is affected/);
  });
  it("a refunded payment (410) is not turned on, and the server's words are shown", async () => {
    const s = server({ "/apps/api/restore": () => [410, { error: "This payment was refunded, so the unlock has ended." }] });
    const r = await restore("pay_TLB12345", s.f, NOW);
    expect(r.ok).toBe(false); expect(!r.ok && r.message).toMatch(/refunded/);
  });
  it("background: stores it, says thank you once, and Pro is on", async () => {
    const st = store(); let thanks = 0;
    const s = server({ "/apps/api/restore": () => [200, { unlock: year }] });
    const d = { store: st, f: s.f, now: () => NOW, thanks: () => { thanks++; } };
    expect((await appRestore(d, "pay_TLB12345")).ok).toBe(true);
    expect(await appPro(d)).toBe(true); expect(thanks).toBe(1); expect((await appStatus(d))?.phase).toBe("active");
  });
  it("background: a shorter pass never replaces lifetime", async () => {
    const st = store({ appPro: { unlock: life, checkedAt: NOW, ok: true, kind: "lifetime" } });
    const s = server({ "/apps/api/restore": () => [200, { unlock: year }] });
    await appRestore({ store: st, f: s.f, now: () => NOW }, "pay_TLB12345");
    expect((st.m.appPro as AppPro).unlock.item).toBe("tab-lifeboat-life");
  });
});

describe("app checkout: hand-over from our paid page (Chrome)", () => {
  const ok = server({ "/apps/api/unlock": () => [200, { ok: true }] }), no = server({ "/apps/api/unlock": () => [200, { ok: false }] });
  const page = "https://kalpalabs.dpdns.org/apps/pay/tlb-year-in/";
  it("only from our checkout pages, only a real unlock, only after our server confirms it", async () => {
    const st = store(); const d = { store: st, f: ok.f, now: () => NOW };
    expect(await appHandoff(d, "https://evil.example", page, { type: "app-unlock", unlock: year })).toBeNull();
    expect(await appHandoff(d, "https://kalpalabs.dpdns.org", "https://kalpalabs.dpdns.org/tab-lifeboat/", { type: "app-unlock", unlock: year })).toBeNull();
    expect(await appHandoff(d, "https://kalpalabs.dpdns.org", page, { type: "app-unlock", unlock: { ...year, sig: "z" } })).toBeNull();
    expect(st.m.appPro).toBeUndefined();
    expect(await appHandoff({ store: st, f: no.f, now: () => NOW }, "https://kalpalabs.dpdns.org", page, { type: "app-unlock", unlock: year })).toEqual({ ok: false });
    expect(st.m.appPro).toBeUndefined();
    expect(await appHandoff(d, "https://kalpalabs.dpdns.org", page, { type: "app-unlock", unlock: year })).toEqual({ ok: true });
    expect(await appPro(d)).toBe(true);
  });
});

describe("app checkout: daily check", () => {
  it("a refund ends Pro the next day; an unreachable server keeps it for 7 days", async () => {
    const st = store({ appPro: { unlock: year, checkedAt: NOW, ok: true, kind: "year" } });
    const down = (async () => { throw new Error("offline"); }) as unknown as typeof fetch;
    await appDaily({ store: st, f: down, now: () => NOW + 2 * DAY });
    expect(await appPro({ store: st, now: () => NOW + 2 * DAY })).toBe(true);
    expect(await appPro({ store: st, now: () => NOW + 8 * DAY })).toBe(false);
    const refunded = server({ "/apps/api/unlock": () => [200, { ok: false }] });
    await appDaily({ store: st, f: refunded.f, now: () => NOW + 3 * DAY });
    expect(await appPro({ store: st, now: () => NOW + 3 * DAY })).toBe(false);
    expect((await appStatus({ store: st, now: () => NOW + 3 * DAY }))?.phase).toBe("ended");
  });
});

describe("app checkout: Firefox asks first", () => {
  it("with no yes from Firefox, no payment ID is sent and no daily check runs", async () => {
    const s = server({ "/apps/api/restore": () => [200, { unlock: year }], "/apps/api/unlock": () => [200, { ok: false }] });
    const st = store({ appPro: { unlock: life, checkedAt: NOW - 3 * DAY, ok: true, kind: "lifetime" } });
    const d = { store: st, f: s.f, now: () => NOW, allowed: async () => false };
    const r = await appRestore(d, "pay_TLB12345");
    expect(r.ok).toBe(false); expect(!r.ok && r.message).toMatch(/Firefox asked/);
    await appDaily(d);
    expect(s.calls).toHaveLength(0);
  });
});
