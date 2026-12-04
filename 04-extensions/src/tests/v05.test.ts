// v0.5 (4 Dec 2026): opt-in usage insights, feedback, Pro trial, trial snapshots kept after the trial.
import "fake-indexeddb/auto";
import { beforeEach, describe, expect, it } from "vitest";
import { daysLeft, PRICES, TRIAL_DAYS, trialActive, UNINSTALL_PAGE } from "../lib/feedback";
import { checkMsg } from "../lib/messages";
import type { Session } from "../lib/model";
import { _clearForTests, listSessions, pruneAuto, putSession } from "../lib/store";
import { backoffMs, batchBody, bucket, clean, cleanFeedback, EVENTS, enqueue, MAX_AGE_MS, POSTHOG, post, QUEUE_MAX } from "../lib/telemetry";

describe("insights: only allow-listed, anonymous properties leave the computer", () => {
  it("drops unknown events and unknown properties; text never passes", () => {
    expect(clean("hack_event", { a: 1 })).toBeNull();
    expect(clean("saved", { scope: "window", where: "popup", tabs: 37, url: "https://bank.test", name: "Salary", title: "x" }))
      .toEqual({ scope: "window", where: "popup", tabs: 26 });
    expect(clean("saved", { scope: "<script>" })).toEqual({});
    expect(clean("searched", { where: "popup", hits: 3, text: "my secret search" })).toEqual({ where: "popup", hits: 2 });
  });
  it("no event may carry a free-text property", () => {
    const free = ["url", "title", "name", "text", "email", "query", "q"];
    for (const props of Object.values(EVENTS)) for (const p of props) expect(free).not.toContain(p);
  });
  it("buckets counts so one number can't identify anyone", () => {
    expect([0, 1, 2, 5, 6, 10, 11, 49, 50, 99, 101, 499, 501, 100000].map(bucket)).toEqual([0, 1, 2, 2, 6, 6, 11, 26, 26, 51, 101, 101, 501, 501]);
    expect(clean("active_day", { days: 12.6, plan: "trial", trial_left: 9 })).toEqual({ days: 13, plan: "trial", trial_left: 9 });
  });
  it("queue keeps the newest 200 and forgets events older than 3 days", () => {
    let q = [{ event: "saved", at: 0, props: {} }];
    q = enqueue(q, { event: "undo", at: MAX_AGE_MS + 1, props: {} }, MAX_AGE_MS + 1);
    expect(q.map((x) => x.event)).toEqual(["undo"]);
    for (let i = 0; i < 250; i++) q = enqueue(q, { event: "saved", at: MAX_AGE_MS + 2 + i, props: {} }, MAX_AGE_MS + 2 + i);
    expect(q.length).toBe(QUEUE_MAX);
  });
  it("builds a PostHog batch with the public key, prefixed names and the random id", () => {
    const b = batchBody([{ event: "saved", at: 0, props: { tabs: 6 } }], "rand-id", { v: "0.5.0", browser: "chrome" });
    expect(b.api_key).toBe(POSTHOG.key);
    expect(POSTHOG.key.startsWith("phc_")).toBe(true);   // the public write-only project key, never a personal key
    expect(POSTHOG.host).toBe("https://eu.i.posthog.com");
    expect(b.batch[0]).toMatchObject({ event: "tl_saved", timestamp: "1970-01-01T00:00:00.000Z", properties: { distinct_id: "rand-id", tabs: 6, app_version: "0.5.0", browser_family: "chrome" } });
  });
  it("post: true only on 2xx; network errors and timeouts are false, never thrown", async () => {
    const ok = await post({}, (async () => new Response("{}", { status: 200 })) as typeof fetch);
    const bad = await post({}, (async () => new Response("", { status: 500 })) as typeof fetch);
    const down = await post({}, (async () => { throw new TypeError("offline"); }) as typeof fetch);
    expect([ok, bad, down]).toEqual([true, false, false]);
  });
  it("backs off 5, 10, 20 minutes … up to 6 hours", () => {
    expect([1, 2, 3].map(backoffMs)).toEqual([5 * 60e3, 10 * 60e3, 20 * 60e3]);
    expect(backoffMs(30)).toBe(6 * 3600e3);
  });
});

describe("feedback form checks", () => {
  it("needs a few words, cuts at 2,000 characters, keeps a good email", () => {
    expect(cleanFeedback({ text: " hi " })).toEqual({ ok: false, error: "Please write a few words first." });
    const r = cleanFeedback({ text: "x".repeat(5000), rating: 4, topic: "idea", email: " me@site.in " });
    expect(r.ok && r.value.text.length).toBe(2000);
    expect(r.ok && r.value).toMatchObject({ rating: 4, topic: "idea", email: "me@site.in" });
  });
  it("refuses a broken email, ignores a bad rating or topic, strips NUL characters", () => {
    expect(cleanFeedback({ text: "hello", email: "not-an-email" }).ok).toBe(false);
    const r = cleanFeedback({ text: "he\u0000llo 👋 తెలుగు", rating: 9, topic: "<b>" });
    expect(r.ok && r.value).toEqual({ rating: null, topic: "other", text: "hello 👋 తెలుగు", email: null });
  });
  it("the message gate accepts the v0.5 types", () => {
    for (const type of ["track", "insights-set", "feedback-send"]) expect(checkMsg({ type, name: "yes" })?.type).toBe(type);
  });
});

describe("Pro trial", () => {
  it("is 14 days and counts whole days left", () => {
    const now = 1_000_000_000_000;
    expect(TRIAL_DAYS).toBe(14);
    expect(trialActive(now + 1, now)).toBe(true);
    expect(trialActive(now, now)).toBe(false);
    expect(trialActive(null, now)).toBe(false);
    expect(daysLeft(now + 13.2 * 864e5, now)).toBe(14);
    expect(daysLeft(now - 1, now)).toBe(0);
  });
  it("shows launch prices in rupees and dollars, and the uninstall page is our own HTTPS site", () => {
    expect(Object.keys(PRICES)).toEqual(["month", "year", "lifetime"]);
    expect(PRICES.year).toMatchObject({ inr: "₹999", usd: "$19" });
    expect(new URL(UNINSTALL_PAGE).origin).toBe("https://akhilkanigicharla.github.io");
  });
});

describe("trial snapshots survive the end of the trial", () => {
  beforeEach(_clearForTests);
  const auto = (id: string, at: number): Session => ({ id, name: id, kind: "auto", createdAt: at, windows: [{ tabs: [{ url: "https://a.test", title: "a" }], groups: [] }] });
  it("free plan keeps the last 3 plus every trial-era snapshot younger than 90 days", async () => {
    const day = 864e5, now = 200 * day, trialEnd = now - 10 * day;
    for (let i = 0; i < 6; i++) await putSession(auto(`trial${i}`, trialEnd - i * day));          // made during the trial
    await putSession(auto("ancient", now - 120 * day));                                           // trial-era but older than 90 days
    for (let i = 0; i < 5; i++) await putSession(auto(`after${i}`, now - i * 60e3));             // made after the trial
    await pruneAuto("free", now, [], trialEnd);
    const ids = (await listSessions()).map((s) => s.id);
    expect(ids).toEqual(expect.arrayContaining(["after0", "after1", "after2", "trial0", "trial5"]));
    expect(ids).not.toContain("after3");
    expect(ids).not.toContain("ancient");
  });
});

describe("v0.5.1 history: thinned, and no copy when nothing changed", () => {
  it("keeps all of the last 2 hours, one per hour for 2 days, one per day to 90 days", async () => {
    const { thinHistory } = await import("../lib/store");
    const min = 60e3, now = 1_000 * 864e5;
    const autos = Array.from({ length: 288 * 100 }, (_, i) => ({ id: `a${i}`, createdAt: now - i * 5 * min }));   // 100 days, every 5 min
    const keep = thinHistory(autos, now);
    expect(keep.size).toBeGreaterThan(24 + 40); expect(keep.size).toBeLessThan(24 + 49 + 91);
    expect(keep.has("a0") && keep.has("a24")).toBe(true);            // newest and 2 hours old
    expect(autos.filter((a) => keep.has(a.id)).every((a) => now - a.createdAt <= 90 * 864e5)).toBe(true);
  });
  it("fingerprint ignores titles but sees addresses, pins and groups", async () => {
    const { fingerprint } = await import("../lib/model");
    const w = (title: string, pinned = false, color = "blue") => ({ windows: [{ tabs: [{ url: "https://a.test", title, pinned, groupKey: "g" }], groups: [{ key: "g", title: "G", color: color as "blue", collapsed: false }] }] });
    expect(fingerprint(w("Loading…"))).toBe(fingerprint(w("Inbox (3)")));
    expect(fingerprint(w("x"))).not.toBe(fingerprint(w("x", true)));
    expect(fingerprint(w("x"))).not.toBe(fingerprint(w("x", false, "red")));
  });
});

describe("v0.6 languages", () => {
  it("Romanian: exact text, numbers and the three plural forms", async () => {
    const { translate } = await import("../lib/i18n");
    expect(translate("Restore", "ro")).toBe("Restaurează");
    expect(["1 tab", "2 tabs", "19 tabs", "20 tabs", "14,491 tabs"].map((s) => translate(s, "ro"))).toEqual(["1 filă", "2 file", "19 file", "20 de file", "14.491 de file"]);
    expect(translate("Saved 29 tabs in 3 groups. Nothing was closed.", "ro")).toBe("Am salvat 29 de file în 3 grupuri. Nimic nu a fost închis.");
    expect(translate("Imported · 121 tabs · 2 groups · just now", "ro")).toBe("Importat · 121 de file · 2 grupuri · chiar acum");
  });
  it("names stay untouched, unknown text stays English, English is never changed", async () => {
    const { translate, supported } = await import("../lib/i18n");
    expect(translate('Deleted "Restore".', "ro")).toBe("Am șters „Restore”.");
    expect(translate("Some brand new sentence.", "ro")).toBe("Some brand new sentence.");
    expect(translate("Restore", "en")).toBe("Restore");
    expect([supported("ro-RO"), supported("RO"), supported("fr"), supported(undefined)]).toEqual(["ro", "ro", "en", "en"]);
  });
  it("every store-listing language has a name and a description of at most 132 characters", async () => {
    const fs = await import("node:fs"); const path = await import("node:path");
    const dir = path.resolve(__dirname, "../public/_locales");
    for (const l of fs.readdirSync(dir)) { const m = JSON.parse(fs.readFileSync(path.join(dir, l, "messages.json"), "utf8")); expect(m.extName.message).toBe("Tab Lifeboat"); expect(m.extDesc.message.length).toBeLessThanOrEqual(132); }
    expect(fs.readdirSync(dir).sort()).toEqual(["de", "en", "es", "fr", "hi", "pt_BR", "ro"]);
  });
});
