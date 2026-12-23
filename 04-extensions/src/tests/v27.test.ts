// v2.7: share links, invite codes, schedules, focus timer, starter packs.
import { deflateRawSync } from "node:zlib";
import { describe, expect, it } from "vitest";
// @ts-expect-error: the licence server is plain JavaScript (00-hq/site/netlify/functions/_tlb/core.mjs)
import { refCode as serverRefCode } from "../../../00-hq/site/netlify/functions/_tlb/core.mjs";
import { checkMsg } from "../lib/messages";
import { safeUrl, type Session } from "../lib/model";
import { PACKS } from "../lib/packs";
import { externalShare, UNLOCKS } from "../lib/pay";
import { applyInvite, cleanCode, inviteUrl, newSecret, refCode, SECRET_RE } from "../lib/refer";
import { checkSchedule, describe as describeSchedule, focusLeft, nextAt } from "../lib/schedule";
import { buildShare, cleanForShare, decodeShare, groupsOf, type Share, SHARE_BASE, SHARE_TABS, shareToSession, targetsFor, targetUrl } from "../lib/share";

const sess: Session = { id: "a", name: "Trip", createdAt: 1, kind: "manual", windows: [{
  groups: [{ key: "g1", title: "Hotels", color: "blue", collapsed: false }, { key: "g2", title: "Trains", color: "green", collapsed: false }],
  tabs: [
    { url: "https://www.booking.com/hotel/in/x.html?utm_source=mail&fbclid=abc&checkin=2026-12-24", title: "Hotel X", groupKey: "g1" },
    { url: "https://www.airbnb.com/rooms/1", title: "Room", groupKey: "g1" },
    { url: "https://example.com/loose", title: "Loose tab" },
    { url: "https://www.irctc.co.in/nget/train-search", title: "IRCTC", groupKey: "g2" },
    { url: "chrome://settings", title: "Settings" },
  ] }] };
const b64u = (b: Buffer) => b.toString("base64").replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const make = (obj: unknown) => `v1.${b64u(deflateRawSync(Buffer.from(JSON.stringify(obj))))}`;

describe("cleaning addresses before they are shared", () => {
  it("removes tracking, keeps what the page needs", () => {
    const c = cleanForShare("https://shop.example/item?id=7&utm_source=x&utm_medium=y&gclid=1&fbclid=2");
    expect(c).toEqual({ url: "https://shop.example/item?id=7", tracking: 4, secrets: 0 });
  });
  it("removes sign-in secrets and says so", () => {
    const c = cleanForShare("https://app.example/home?code=abc&state=xyz&tab=2");
    expect(c.url).toBe("https://app.example/home?tab=2"); expect((c as { secrets: number }).secrets).toBe(2);
    expect(cleanForShare("https://s3.amazonaws.com/b/f.pdf?X-Amz-Signature=1&X-Amz-Credential=2").url).toBe("https://s3.amazonaws.com/b/f.pdf");
    expect(cleanForShare("https://app.example/#access_token=zzz&token_type=bearer").url).toBe("https://app.example/");
    expect(cleanForShare("https://u:p@site.example/").url).toBe("https://site.example/");
  });
  it("keeps a YouTube time and ordinary addresses as they are", () => {
    expect(cleanForShare("https://www.youtube.com/watch?v=abc&t=90s").url).toBe("https://www.youtube.com/watch?v=abc&t=90s");
    expect(cleanForShare("https://te.wikipedia.org/wiki/తెలుగు").url).toContain("te.wikipedia.org/wiki/");
  });
  it("leaves out private pages, home-network pages and non-web pages", () => {
    expect(cleanForShare("https://accounts.example/reset-password?u=1")).toEqual({ url: null, why: "private" });
    expect(cleanForShare("https://id.example/oauth2/authorize?x=1")).toEqual({ url: null, why: "private" });
    expect(cleanForShare("http://192.168.1.1/admin")).toEqual({ url: null, why: "local" });
    expect(cleanForShare("http://printer.local/")).toEqual({ url: null, why: "local" });
    expect(cleanForShare("javascript:alert(1)")).toEqual({ url: null, why: "not-web" });
    expect(cleanForShare("file:///C:/secret.txt")).toEqual({ url: null, why: "not-web" });
  });
});

describe("share links", () => {
  it("round trip keeps groups, names, colours and order", async () => {
    const b = await buildShare({ name: "Trip", groups: groupsOf(sess) }, SHARE_TABS.free);
    expect(b.url.startsWith(`${SHARE_BASE}#v1.`)).toBe(true);
    expect(b.tabs).toBe(4); expect(b.left.other).toBe(1); expect(b.tracking).toBe(2); expect(b.titles).toBe(true);
    const d = await decodeShare(b.url);
    expect(d.name).toBe("Trip");
    expect(d.groups.map((g) => [g.title, g.color, g.tabs.length])).toEqual([["Hotels", "blue", 2], ["", "", 1], ["Trains", "green", 1]]);
    expect(d.groups[0]!.tabs[0]!.url).toBe("https://www.booking.com/hotel/in/x.html?checkin=2026-12-24");
    const s = shareToSession(d, "x");
    expect(s.source).toBe("share"); expect(s.windows[0]!.groups.map((g) => g.title)).toEqual(["Hotels", "Trains"]);
    expect(s.windows[0]!.tabs[2]!.groupKey).toBeNull();
  });
  it("one group only", async () => {
    const g = groupsOf(sess, { wi: 0, key: "g2" });
    expect(g).toEqual([{ title: "Trains", color: "green", tabs: [{ url: "https://www.irctc.co.in/nget/train-search", title: "IRCTC" }] }]);
  });
  it("Free shares 20 tabs, Pro 100, and says how many were left out", async () => {
    const many: Share = { name: "Big", groups: [{ title: "", color: "", tabs: Array.from({ length: 130 }, (_, i) => ({ url: `https://example.com/p/${i}`, title: `Page ${i}` })) }] };
    const free = await buildShare(many, SHARE_TABS.free); expect(free.tabs).toBe(20); expect(free.cut).toBe(110);
    const pro = await buildShare(many, SHARE_TABS.pro); expect(pro.tabs).toBe(100); expect(pro.cut).toBe(30);
    expect((await decodeShare(pro.url)).tabs).toBe(100);
  });
  it("drops titles when the link would pass the length email apps keep", async () => {
    const long: Share = { name: "Reading", groups: [{ title: "", color: "", tabs: Array.from({ length: 80 }, (_, i) => ({ url: `https://news.example.org/2026/12/19/a-long-article-path-${i}-${Math.random().toString(36).slice(2)}`, title: `A rather long headline number ${i} about ${Math.random().toString(36).slice(2)} ${Math.random().toString(36).slice(2)}` })) }] };
    const b = await buildShare(long, 100);
    expect(b.tabs).toBe(80); expect(b.titles).toBe(false);
    expect((await decodeShare(b.url)).groups[0]!.tabs.every((t) => t.title === "")).toBe(true);
    const small = await buildShare({ ...long, groups: [{ ...long.groups[0]!, tabs: long.groups[0]!.tabs.slice(0, 10) }] }, 100);
    expect(small.titles).toBe(true);   // 10 tabs fit with their titles
  });
  it("adds the sharer's invite code only when it is valid", async () => {
    expect((await decodeShare((await buildShare({ name: "", groups: groupsOf(sess), ref: "K7M2Q9XA" }, 20)).url)).ref).toBe("K7M2Q9XA");
    expect((await decodeShare((await buildShare({ name: "", groups: groupsOf(sess), ref: "bad!" }, 20)).url)).ref).toBeUndefined();
  });
  it("decoding never trusts the link: non-web addresses dropped, junk refused, a zip bomb stopped", async () => {
    const d = await decodeShare(make({ n: "x", g: [["G", "nope", [["javascript:alert(1)", "bad"], ["https://ok.example/", "<b>hi</b>"], ["data:text/html,1", ""]]]] }));
    expect(d.tabs).toBe(1); expect(d.dropped).toBe(2); expect(d.groups[0]!.color).toBe(""); expect(d.groups[0]!.tabs[0]!.title).toBe("<b>hi</b>");
    await expect(decodeShare("")).rejects.toMatchObject({ kind: "empty" });
    await expect(decodeShare("#v2.abc")).rejects.toMatchObject({ kind: "newer" });
    await expect(decodeShare("#v1.@@@")).rejects.toMatchObject({ kind: "bad" });
    await expect(decodeShare(make({ g: [] }))).rejects.toMatchObject({ kind: "bad" });
    await expect(decodeShare(make({ n: "x", g: [["", "", [["https://a.example/", "a".repeat(300_000)]]]] }))).rejects.toMatchObject({ kind: "too-big" });
  });
  it("caps a hostile link at 100 tabs and 20 groups", async () => {
    const d = await decodeShare(make({ n: "x", g: Array.from({ length: 40 }, (_, i) => [`G${i}`, "red", Array.from({ length: 10 }, (_, j) => [`https://e.example/${i}/${j}`, ""])]) }));
    expect(d.tabs).toBeLessThanOrEqual(100); expect(d.groups.length).toBeLessThanOrEqual(20);
  });
  it("app links are well-formed and email/SMS are offered only for short links", () => {
    expect(targetUrl("whatsapp", "https://k/s/#v1.a", "hi")).toBe("https://wa.me/?text=hi%0Ahttps%3A%2F%2Fk%2Fs%2F%23v1.a");
    expect(targetUrl("telegram", "https://k/s/#v1.a", "hi")).toBe("https://t.me/share/url?url=https%3A%2F%2Fk%2Fs%2F%23v1.a&text=hi");
    expect(targetUrl("email", "u", "t", "S")).toBe("mailto:?subject=S&body=t%0Au");
    expect(targetsFor(1500)).toContain("email"); expect(targetsFor(4000)).not.toContain("email"); expect(targetsFor(4000)).toContain("whatsapp");
  });
});

describe("invite codes", () => {
  it("are the same in the extension and on the server", async () => {
    for (let i = 0; i < 20; i++) { const s = newSecret(); expect(s).toMatch(SECRET_RE); expect(await refCode(s)).toBe(serverRefCode(s)); }
    expect(await refCode(newSecret())).toMatch(/^[A-HJ-NP-Z2-9]{8}$/);
    expect(inviteUrl("K7M2Q9XA")).toBe("https://kalpalabs.dpdns.org/tab-lifeboat/invite/#K7M2Q9XA");
  });
  it("typed codes are forgiving", () => { expect(cleanCode(" k7m2-q9xa ")).toBe("K7M2Q9XA"); expect(cleanCode("K7M2Q9X0")).toBeNull(); expect(cleanCode(7)).toBeNull(); });
  it("the friend gets 7 extra days once, never with their own code, never on paid Pro", () => {
    const now = Date.UTC(2026, 11, 19), D = 864e5;
    expect(applyInvite("K7M2Q9XA", { own: "AAAAAAAA", invitedBy: undefined, trialEnds: now + 3 * D, paid: false }, now)).toEqual({ ok: true, days: 7, trialEnds: now + 10 * D });
    expect(applyInvite("K7M2Q9XA", { own: "AAAAAAAA", invitedBy: undefined, trialEnds: now - 30 * D, paid: false }, now)).toEqual({ ok: true, days: 7, trialEnds: now + 7 * D });
    expect(applyInvite("K7M2Q9XA", { own: "K7M2Q9XA", invitedBy: undefined, trialEnds: null, paid: false }, now)).toEqual({ ok: false, error: "own" });
    expect(applyInvite("K7M2Q9XA", { own: "AAAAAAAA", invitedBy: "BBBBBBBB", trialEnds: null, paid: false }, now)).toEqual({ ok: false, error: "used" });
    expect(applyInvite("K7M2Q9XA", { own: "AAAAAAAA", invitedBy: undefined, trialEnds: null, paid: true }, now)).toEqual({ ok: false, error: "pro" });
    expect(applyInvite("nope", { own: null, invitedBy: undefined, trialEnds: null, paid: false }, now)).toEqual({ ok: false, error: "bad" });
  });
});

describe("our site may ask only a few things", () => {
  const O = "https://kalpalabs.dpdns.org", U = "https://kalpalabs.dpdns.org/tab-lifeboat/s/";
  it("accepts ping, a share link and an invite code from our pages", () => {
    expect(externalShare(O, U, { type: "ping" })).toEqual({ type: "ping", value: "" });
    expect(externalShare(O, U, { type: "share-open", link: "v1.abc_-" })).toEqual({ type: "share-open", value: "v1.abc_-" });
    expect(externalShare(O, `${O}/tab-lifeboat/invite/`, { type: "invite", code: "K7M2Q9XA" })).toEqual({ type: "invite", value: "K7M2Q9XA" });
  });
  it("refuses other sites, other paths and anything malformed", () => {
    expect(externalShare("https://evil.example", U, { type: "ping" })).toBeNull();
    expect(externalShare(O, `${O}/kits/`, { type: "ping" })).toBeNull();
    expect(externalShare(O, U, { type: "share-open", link: "javascript:1" })).toBeNull();
    expect(externalShare(O, U, { type: "share-open", link: `v1.${"a".repeat(70_000)}` })).toBeNull();
    expect(externalShare(O, U, { type: "invite", code: "<script>" })).toBeNull();
    expect(externalShare(O, U, { type: "licence-set", key: "TLB1.x" })).toBeNull();   // left to the licence check
    expect(externalShare(O, U, ["ping"])).toBeNull();
  });
  it("new page messages pass the message check", () => {
    for (const t of ["share-open", "share-save", "refer-status", "invite-use", "refer-claim", "pack-add", "schedule-list", "schedule-set", "schedule-delete", "focus-start", "focus-stop", "focus-status"]) expect(checkMsg({ type: t })).not.toBeNull();
  });
});

describe("schedules and focus", () => {
  it("next opening time", () => {
    const mon0830 = new Date(2026, 11, 21, 8, 30).getTime();   // Monday 21 Dec 2026, 08:30 local
    expect(new Date(nextAt([1, 2, 3, 4, 5], "09:00", mon0830)!).getHours()).toBe(9);
    expect(new Date(nextAt([1, 2, 3, 4, 5], "09:00", mon0830)!).getDate()).toBe(21);
    const fri1000 = new Date(2026, 11, 25, 10, 0).getTime();   // Friday 10:00: next weekday 9:00 is Monday 28
    expect(new Date(nextAt([1, 2, 3, 4, 5], "09:00", fri1000)!).getDate()).toBe(28);
    expect(nextAt([], "09:00")).toBeNull(); expect(nextAt([1], "9am")).toBeNull();
  });
  it("checks what the page sends", () => {
    expect(checkSchedule({ id: "1", sessionId: "s", days: [], at: "09:00" })).toBe("Pick at least one day.");
    expect(checkSchedule({ id: "1", sessionId: "s", days: [1], at: "25:00" })).toBe("Pick a time to open it.");
    expect(checkSchedule({ id: "1", sessionId: "s", days: [1], at: "09:00", closeAt: "09:00" })).toMatch(/different/);
    expect(checkSchedule({ id: "1", sessionId: "s", days: [5, 1, 1, 9], at: "09:00", closeAt: "18:00", name: "Work" })).toEqual({ id: "1", sessionId: "s", name: "Work", days: [1, 5], at: "09:00", closeAt: "18:00", on: true });
  });
  it("describes a schedule in plain words", () => {
    expect(describeSchedule({ days: [1, 2, 3, 4, 5], at: "09:00", closeAt: "18:00" })).toBe("Weekdays at 09:00, saves and closes at 18:00");
    expect(describeSchedule({ days: [0, 6], at: "10:30" })).toBe("Weekends at 10:30");
  });
  it("minutes left", () => { expect(focusLeft({ until: 10 * 6e4 }, 0)).toBe(10); expect(focusLeft({ until: 0 }, 5)).toBe(0); expect(focusLeft(null)).toBe(0); });
});

describe("starter packs and the Pro list", () => {
  it("every pack link is a plain web address and ids are unique", () => {
    expect(new Set(PACKS.map((p) => p.id)).size).toBe(PACKS.length);
    for (const p of PACKS) for (const [u, t] of p.tabs) { expect(safeUrl(u)).toBe(u); expect(u.startsWith("https://")).toBe(true); expect(t.length).toBeGreaterThan(0); }
  });
  it("Pro lists the new things", () => { expect(UNLOCKS).toContain("Share up to 100 tabs in one link (Free shares 20)"); });
});

import { checkRules, cleanSite, type GroupRule, globMatch, ruleFor } from "../lib/autogroup";
describe("auto-group rules", () => {
  const rules = checkRules([{ title: "Work", color: "blue", sites: ["https://www.GitHub.com/", "*.atlassian.net", "docs.google.com/document"] }, { title: "Watch", color: "red", sites: ["youtube.com"] }]) as GroupRule[];
  it("cleans what the person typed", () => {
    expect(cleanSite(" https://www.GitHub.com/ ")).toBe("github.com"); expect(cleanSite("docs.google.com/document?x=1")).toBe("docs.google.com/document");
    expect(cleanSite("")).toBeNull(); expect(cleanSite("two words")).toBeNull(); expect(cleanSite("/path")).toBeNull();
    expect(checkRules([{ title: "", sites: ["a.com"] }])).toBe("Give the group a name.");
    expect(checkRules([{ title: "X", sites: [] }])).toMatch(/at least one site/);
    expect(checkRules(Array.from({ length: 21 }, () => ({ title: "X", sites: ["a.com"] })))).toMatch(/up to 20/);
  });
  it("matches hosts, subdomains, paths and wildcards", () => {
    expect(Array.isArray(rules)).toBe(true);
    expect(ruleFor("https://github.com/anthropics/x", rules)?.title).toBe("Work");
    expect(ruleFor("https://gist.github.com/a", rules)?.title).toBe("Work");
    expect(ruleFor("https://kalpa.atlassian.net/jira/1", rules)?.title).toBe("Work");
    expect(ruleFor("https://docs.google.com/document/d/1/edit", rules)?.title).toBe("Work");
    expect(ruleFor("https://docs.google.com/spreadsheets/d/1", rules)).toBeNull();
    expect(ruleFor("https://m.youtube.com/watch?v=1", rules)?.title).toBe("Watch");
    expect(ruleFor("https://notgithub.com/", rules)).toBeNull();
    expect(ruleFor("chrome://settings", rules)).toBeNull();
  });
  it("wildcard matching is linear and exact at both ends", () => {
    expect(globMatch("a*b*c", "axxbyyc")).toBe(true); expect(globMatch("a*b*c", "axxbyy")).toBe(false); expect(globMatch("*.x.com", "x.com")).toBe(false);
    const t0 = performance.now(); globMatch(`${"*a".repeat(50)}b`, "a".repeat(5000)); expect(performance.now() - t0).toBeLessThan(200);
  });
});
