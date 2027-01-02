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
    expect(Object.keys(PRICES)).toEqual(["month", "year", "lifetime"]);   // 22 Dec 2026: monthly, yearly, lifetime (weekly dropped)
    for (const p of Object.values(PRICES)) for (const c of ["usd", "eur", "inr"] as const) expect(p[c]).toMatch(/^[$€₹]\d/);
    expect(UNINSTALL_PAGE.startsWith("https://kalpalabs.dpdns.org/tab-lifeboat/")).toBe(true);   // main site, not the old repo address (22 Dec 2026)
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
    expect([supported("ro-RO"), supported("RO"), supported("pt-BR"), supported("ko"), supported(undefined)]).toEqual(["ro", "ro", "pt", "en", "en"]);
  });
  it("every store-listing language has a name and a description of at most 132 characters", async () => {
    const fs = await import("node:fs"); const path = await import("node:path");
    const dir = path.resolve(__dirname, "../public/_locales");
    for (const l of fs.readdirSync(dir)) { const m = JSON.parse(fs.readFileSync(path.join(dir, l, "messages.json"), "utf8")); expect(m.extName.message.startsWith("Tab Lifeboat")).toBe(true); expect(m.extName.message.length).toBeLessThanOrEqual(75);   /* Google's limit; the house limit of 45 gave way to the name Akhil picked on 31 Dec 2026 */ expect(m.extDesc.message.length).toBeLessThanOrEqual(132); }
    expect(fs.readdirSync(dir).sort()).toEqual(["de", "en", "es", "fr", "hi", "id", "it", "ja", "pl", "pt_BR", "ro", "ru", "tr"]);
  });
});

describe("v0.7 every language file is complete and well-formed", () => {
  it("each language has every key, and uses only the placeholders its key provides", async () => {
    const { LANGS } = await import("../lib/i18n");
    const keys = Object.keys(LANGS.ro!.dict);
    expect(Object.keys(LANGS).sort()).toEqual(["de", "es", "fr", "hi", "id", "it", "ja", "pl", "pt", "ro", "ru", "tr"]);
    for (const [code, { dict }] of Object.entries(LANGS)) for (const k of keys) {
      const v = dict[k]; expect(v, `${code}: missing "${k.slice(0, 40)}"`).toBeDefined();
      const slots = (k.match(/\{[nts]\}/g) ?? []).length;
      for (const form of typeof v === "string" ? [v] : Object.values(v!)) {
        const used = [...(form as string).matchAll(/\$(\d)/g)].map((m) => Number(m[1]));
        expect(Math.max(0, ...used), `${code}: "${k.slice(0, 40)}" uses a placeholder its key doesn't have`).toBeLessThanOrEqual(slots);
        if (slots) for (let i = 1; i <= slots; i++) expect(used, `${code}: "${k.slice(0, 40)}" drops $${i}`).toContain(i);
      }
    }
  });
  it("sample sentences in each language", async () => {
    const { translate } = await import("../lib/i18n");
    expect(translate("Saved 2 tabs. Nothing was closed.", "es")).toBe("Se guardaron 2 pestañas. No se cerró nada.");
    expect(translate("1 tab · just now", "de")).toBe("1 Tab · gerade eben");
    expect(translate("14,491 tabs", "de")).toBe("14.491 Tabs");
    expect(translate("Restore", "fr")).toBe("Restaurer");
    expect(translate("Found 2 tabs in 1 session.", "pt")).toBe("2 abas encontradas em 1 sessão.");
    expect(translate("3 tabs in 2 groups", "hi")).toBe("2 ग्रुप में 3 टैब");
  });
});

describe("v0.7 review fixes", () => {
  it("a name is never rewritten by a catch-all pattern", async () => {
    const { translate } = await import("../lib/i18n");
    expect(translate("Made in China", "ro")).toBe("Made in China");
    expect(translate("Trip in May", "es")).toBe("Trip in May");
    expect(translate("Show me the money", "de")).toBe("Show me the money");
    expect(translate("Edit: Trip in May", "ro")).toBe("Editare: Trip in May");
    expect(translate("29 tabs in 3 groups", "ro")).toBe("29 de file în 3 grupuri");
    expect(translate("deleted just now", "ro")).toBe("șters chiar acum");
  });
  it("the key list other languages are aligned to has not shifted", async () => {
    const { LANGS } = await import("../lib/i18n"); const keys = Object.keys(LANGS.ro!.dict);
    // v2.0 appends 23 keys after 348, v2.1 31 more and v2.2 19 more, v2.7 206 more after 618, v2.8 38 new keys from locales/v28-eu.ts at the end, v2.9 10 from locales/v29.ts (no other language reads them by position); earlier positions must never move (other languages are lists by position)
    expect([keys[0], keys[17], keys[78], keys[157], keys[224], keys[348], keys[349], keys[371], keys[372], keys[402], keys[403], keys[421], keys[422], keys[423], keys[427], keys[428], keys[506], keys[515], keys[516], keys[552], keys[554], keys[597], keys[618], keys[619], keys[824], keys[825], keys[853], keys[854], keys[857], keys[861], keys[862], keys.length]).toEqual(["{n} tab", "just now", "Restore", "Feedback", "Language", "Something went wrong. Nothing was sent.", "Weekly", "Off. Backups are private to your Google account but not locked.", "Snooze this tab…", "Nothing snoozed.", "Spaces", "Auto-archive tabs you haven't used for a day, saved first so nothing is lost", "Up to 12 spaces (Free has 3)", "Delete \"{s}\" forever? This can't be undone.", "Cancel this snooze? The tab won't come back by itself.", "Snoozed. It comes back {t}. Find it in Backups & settings.", "{n} page", "{n} computers", "Edit note", "Private by design: your tabs never leave this computer unless you turn on Google Drive backup, and then they go only to your own Drive.", "Bookmarks file: Chrome, Edge, Brave, Firefox and Safari can all import it.", "Yes, go ahead", "{t} saved · a new copy every 5 minutes", "{n} tab group", "Share the group Unnamed group", "Auto groups", "e.g. github.com, *.atlassian.net, docs.google.com/document", "Closed window", "Reopen them", "Not really", "Renews every year until you cancel.", 863 + 38 + 10 + 22 + 9 + 5]);   // v2.9: 10 keys from locales/v29.ts, then 20 keys from locales/v30.ts (payments, spare copy, Firefox consent); 25 Dec: 9 from locales/v31.ts (settings groups, Show / Hide), then 5 from locales/v32.ts (nothing saved yet)
  });
  it("old records without a groups list are completed when read", async () => {
    const { putSession, getSession, listSessions, _clearForTests } = await import("../lib/store"); const { countTabs } = await import("../lib/model");
    await _clearForTests();
    await putSession({ id: "old", name: "Old", kind: "manual", createdAt: 1, windows: [{ tabs: [{ url: "https://a.test", title: "a" }] }] } as unknown as Session);
    expect(countTabs((await getSession("old"))!)).toEqual({ tabs: 1, groups: 0, windows: 1 });
    expect(countTabs((await listSessions())[0]!).groups).toBe(0);
  });
  it("captureAll reports exactly the tabs it stored", async () => {
    const { captureAll } = await import("../lib/capture");
    const br = { windows: { getAll: async () => [{ id: 1, incognito: false, focused: true, tabs: [{ id: 5, url: "https://a.test", title: "a", pinned: true, groupId: -1 }, { id: 6, url: "", title: "loading", groupId: -1 }, { id: 7, url: "file:///x.pdf", title: "pdf", groupId: -1 }] }, { id: 2, incognito: true, tabs: [{ id: 9, url: "https://secret.test", groupId: -1 }] }] }, tabGroups: { get: async () => ({}) } };
    const stored: { id: number; url: string; pinned: boolean; windowId: number }[] = [];
    await captureAll(br as never, "manual", "x", undefined, stored);
    expect(stored.map((t) => t.id)).toEqual([5, 7]);
  });
});
