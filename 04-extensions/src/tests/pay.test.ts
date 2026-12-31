// v2.4 payments: where a licence stands over its life, and who may hand a key to the extension.
import { describe, expect, it } from "vitest";
import type { Licence } from "../lib/licence";
import { externalKey, planWord, proState, soonFor, UNLOCKS } from "../lib/pay";

const D = 864e5, NOW = Date.UTC(2026, 11, 17);
const lic = (kind: Licence["kind"], exp: number | null): Licence => ({ v: 1, id: "test-1", kind, iat: NOW - 30 * D, exp });

describe("proState: the life of a plan", () => {
  it("no key: none", () => expect(proState(null, NOW).phase).toBe("none"));
  it("lifetime never ends", () => expect(proState(lic("lifetime", null), NOW)).toEqual({ phase: "lifetime", kind: "lifetime", endsAt: null, graceUntil: null }));
  it("a month with 10 days left is active", () => expect(proState(lic("month", NOW + 10 * D), NOW).phase).toBe("active"));
  it("last 3 days of a month, last 2 days of a week: soon", () => {
    expect(proState(lic("month", NOW + 3 * D), NOW).phase).toBe("soon");
    expect(proState(lic("week", NOW + 2 * D), NOW).phase).toBe("soon");
    expect(proState(lic("week", NOW + 2 * D + 1), NOW).phase).toBe("active");
    expect(soonFor("week")).toBe(2 * D);
  });
  it("after the end date, inside the grace days: grace (Pro stays on while the bank's renewal goes through)", () => {
    const s = proState(lic("week", NOW - D), NOW);
    expect(s.phase).toBe("grace"); expect(s.graceUntil).toBe(NOW + 2 * D);   // v2.6: a week gets 3 grace days too (India debits 48-51 h late)
    expect(proState(lic("month", NOW - 3 * D), NOW).phase).toBe("grace");   // a month gets 3
  });
  it("past the grace days: ended", () => {
    expect(proState(lic("week", NOW - 2.5 * D), NOW).phase).toBe("grace");   // 60 h after renewal day: still on
    expect(proState(lic("week", NOW - 3 * D - 1), NOW).phase).toBe("ended");
    expect(proState(lic("month", NOW - 3 * D - 1), NOW).phase).toBe("ended");
  });
  it("plan words", () => expect(["week", "month", "year", "lifetime"].map((k) => planWord(k as Licence["kind"]))).toEqual(["weekly", "monthly", "yearly", "for life"]));
  it("the unlock list is the Pro card's list, 14 items (v2.7 adds sharing, schedules, focus; v2.8 daily restore points, locked files)", () => expect(UNLOCKS.length).toBe(14));
});

describe("externalKey: only our own site, only a key", () => {
  const good = { type: "licence-set", key: "TLB1.abc.def" };
  it("our site with a key: accepted (still verified later)", () => expect(externalKey("https://kalpalabs.dpdns.org", good)).toBe("TLB1.abc.def"));
  it("any other site: refused", () => {
    for (const o of ["https://evil.example", "http://kalpalabs.dpdns.org", "https://kalpalabs.dpdns.org.evil.example", undefined]) expect(externalKey(o, good)).toBeNull();
  });
  it("anything but a key message: refused", () => {
    for (const m of [null, [], "TLB1.a.b", { type: "status" }, { type: "licence-set" }, { type: "licence-set", key: 5 }, { type: "licence-set", key: "hello" }, { type: "licence-set", key: `TLB1.${"a".repeat(2000)}` }])
      expect(externalKey("https://kalpalabs.dpdns.org", m)).toBeNull();
  });
  it("copy-paste spaces are removed", () => expect(externalKey("https://kalpalabs.dpdns.org", { type: "licence-set", key: "TLB1.ab c.d\nef" })).toBe("TLB1.abc.def"));
});

describe("v2.6 audit fixes", () => {
  it("a key from checkout never swaps a longer plan for a shorter one", async () => {
    const { replaces } = await import("../lib/pay");
    expect(replaces({ exp: null }, { exp: 9e12 })).toBe(false);   // lifetime stays
    expect(replaces({ exp: 100 }, { exp: null })).toBe(true);     // weekly -> lifetime
    expect(replaces({ exp: 100 }, { exp: 200 })).toBe(true);      // renewal key
    expect(replaces({ exp: 200 }, { exp: 100 })).toBe(false);     // an old key handed over again
  });
  it("Drive lines are only promised where Drive backup can be turned on", async () => {
    const { unlocksFor, UNLOCKS } = await import("../lib/pay");
    expect(unlocksFor(true)).toEqual([...UNLOCKS]);
    expect(unlocksFor(false).some((u) => /Drive/.test(u))).toBe(false);
    expect(unlocksFor(false).length).toBe(UNLOCKS.length - 4);
  });
});

describe("v2.6 error counts", () => {
  it("only a part name and a fixed reason word are ever sent", async () => {
    const { clean, failWord } = await import("../lib/telemetry");
    const { DriveError } = await import("../lib/drive");
    expect(failWord(new DriveError("offline", "x"))).toBe("offline");
    expect(failWord(Object.assign(new Error("x"), { name: "QuotaExceededError" }))).toBe("disk_full");
    expect(failWord(new Error("This backup has more than 250,000 tabs."))).toBe("too_big");
    expect(failWord(new Error("https://secret.example/path failed"))).toBe("unknown");
    expect(clean("error", { area: "drive_backup", fail: "offline", message: "https://secret.example" })).toEqual({ area: "drive_backup", fail: "offline" });
    expect(clean("error", { area: "elsewhere", fail: "offline" })).toEqual({ fail: "offline" });
    expect(clean("exported", { kind: "html" })).toEqual({ kind: "html" });
  });
});

describe("v2.6 renewals and refunds reach the extension", () => {
  it("asks the licence server only when it can matter, and never more than every 6 hours", async () => {
    const { refreshDue } = await import("../lib/pay");
    const D = 864e5, now = 1_800_000_000_000;
    expect(refreshDue(null, null, now)).toBe(false);
    expect(refreshDue({ exp: now + 5 * D }, now - 36e5 * 24, now)).toBe(false);  // mid-plan, asked yesterday: nothing to ask
    expect(refreshDue({ exp: now + 20 * D }, now - 8 * D, now)).toBe(true);    // mid-month: a weekly look for a refund
    expect(refreshDue({ exp: now + 1 * D }, null, now)).toBe(true);            // renewal coming
    expect(refreshDue({ exp: now - 2 * D }, null, now)).toBe(true);            // in grace: the renewed key may be waiting
    expect(refreshDue({ exp: now - 31 * D }, null, now)).toBe(false);          // long over
    expect(refreshDue({ exp: now + 1 * D }, now - 2 * 36e5, now)).toBe(false); // asked 2 h ago
    expect(refreshDue({ exp: null }, null, now)).toBe(true);                    // lifetime: weekly check for a refund
    expect(refreshDue({ exp: null }, now - 3 * D, now)).toBe(false);
    expect(refreshDue({ exp: null }, now - 8 * D, now)).toBe(true);
  });
});
