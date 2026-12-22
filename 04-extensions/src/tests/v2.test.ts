// v2.0 (12 Dec 2026): weekly / monthly / lifetime plans, locked Drive backups, restore check after upload,
// Google sign-in for Edge/Brave, and the Markdown (Arc) importer.
import { describe, expect, it } from "vitest";
// @ts-expect-error plain Node ESM tool without types
import { keygen, sign } from "../tools/licence.mjs";
import { driveFileName, pack, unpack, upload, verifyBackup } from "../lib/drive";
import { PRICES, yearlySaving } from "../lib/feedback";
import { detectAndParse, looksMarkdown, parseMarkdown } from "../lib/importers";
import { GRACE_MS, graceFor, publicJwk, verifyLicence } from "../lib/licence";
import { checkMsg } from "../lib/messages";
import { authUrl, needsWebFlow, parseRedirect } from "../lib/oauth";
import { fromStored, header, isLocked, LockedError, lock, newVault, passphraseIssue, toStored, unlock, WRONG } from "../lib/vault";
import { fakeDrive } from "./fake-drive";

const DAY = 864e5;
const NOW = Date.UTC(2026, 11, 12);
const FAST = 2000;   // PBKDF2 iterations in tests; the extension uses 600,000

describe("plans: weekly, monthly, lifetime", async () => {
  const a = await keygen(); const pub = publicJwk(a.publicLine);
  it("a weekly key unlocks Pro for 7 days plus a 3-day grace (India renewals debit 48-51 h late), then stops", async () => {
    const key = await sign(a.priv, { kind: "week", id: "pay_WEEK01", now: NOW });
    expect((await verifyLicence(key, pub, NOW + 6 * DAY)).ok).toBe(true);
    expect((await verifyLicence(key, pub, NOW + 9.9 * DAY)).ok).toBe(true);
    expect(await verifyLicence(key, pub, NOW + 10.1 * DAY)).toEqual({ ok: false, reason: "expired" });
  });
  it("monthly keeps the 3-day grace; lifetime never runs out; old yearly keys still work", async () => {
    expect(graceFor("week")).toBe(GRACE_MS); expect(graceFor("month")).toBe(GRACE_MS);
    const month = await sign(a.priv, { kind: "month", id: "pay_MONTH1", now: NOW });
    expect((await verifyLicence(month, pub, NOW + 33 * DAY)).ok).toBe(true);
    expect((await verifyLicence(month, pub, NOW + 35 * DAY)).ok).toBe(false);
    const life = await sign(a.priv, { kind: "lifetime", id: "pay_LIFE01", now: NOW });
    expect((await verifyLicence(life, pub, NOW + 9000 * DAY)).ok).toBe(true);
    expect((await verifyLicence(await sign(a.priv, { kind: "year", id: "pay_YEAR01", now: NOW }), pub, NOW + DAY)).ok).toBe(true);
  });
  it("the tool refuses an unknown plan", async () => {
    await expect(sign(a.priv, { kind: "decade", id: "pay_X1234", now: NOW })).rejects.toThrow(/week, month/);
  });
  it("price cards: week, month, lifetime in every currency; monthly saving computed from the shown prices", () => {
    expect(Object.keys(PRICES)).toEqual(["month", "year", "lifetime"]);   // 22 Dec 2026: weekly dropped, yearly added
    expect([PRICES.month.usd, PRICES.year.usd, PRICES.lifetime.usd]).toEqual(["$4", "$19", "$36"]);   // Akhil, 22 Dec 2026: "swap to $19 a year and $36 lifetime"
    expect([PRICES.month.eur, PRICES.year.eur, PRICES.lifetime.eur]).toEqual(["€4", "€19", "€36"]);
    expect([PRICES.month.inr, PRICES.year.inr, PRICES.lifetime.inr]).toEqual(["₹149", "₹599", "₹1,299"]);
    for (const c of ["usd", "eur", "inr"] as const) {   // in every currency a year costs less than lifetime and less than 12 months
      const n = (t: string) => Number(t.replace(/[^0-9.]/g, ""));
      expect(n(PRICES.year[c])).toBeLessThan(n(PRICES.lifetime[c])); expect(n(PRICES.year[c])).toBeLessThan(12 * n(PRICES.month[c]));
    }
    expect(yearlySaving("$4", "$19")).toBe(60);
    expect(yearlySaving("₹149", "₹599")).toBe(66);
    expect(yearlySaving("₹149", "₹1,299")).toBe(27);   // the comma in ₹1,299 is read as a thousands mark
    expect(yearlySaving("$1", "$20")).toBe(0);   // never a negative "saving"
    expect(yearlySaving("", "$3")).toBe(0);
  });
});

describe("locked backups (AES-256-GCM, PBKDF2)", () => {
  it("passphrase rules are plain English", () => {
    expect(passphraseIssue("short")).toMatch(/at least 10/);
    expect(passphraseIssue("          ")).toMatch(/at least 10/);
    expect(passphraseIssue("x".repeat(501))).toMatch(/too long/);
    expect(passphraseIssue("my blue lifeboat 42")).toBeNull();
  });
  it("locks and unlocks: with the stored key and with the passphrase on a new computer (Telugu + emoji)", async () => {
    const v = await newVault("మా ఇంటి పడవ 🛟 2026", FAST);
    const plain = new TextEncoder().encode("tabs ట్యాబ్స్ 🚀");
    const box = await lock(v, plain);
    expect(isLocked(box)).toBe(true); expect(header(box).iterations).toBe(FAST);
    expect(new TextDecoder().decode(box)).not.toContain("tabs");
    expect(new TextDecoder().decode(await unlock(box, { vault: v }))).toBe("tabs ట్యాబ్స్ 🚀");
    expect(new TextDecoder().decode(await unlock(box, { passphrase: "మా ఇంటి పడవ 🛟 2026" }))).toBe("tabs ట్యాబ్స్ 🚀");
    // two locks of the same bytes differ (fresh IV each time)
    expect(Buffer.from(await lock(v, plain)).equals(Buffer.from(box))).toBe(false);
  });
  it("wrong passphrase, missing passphrase, a changed byte and a newer format all fail safely", async () => {
    const v = await newVault("correct horse battery", FAST);
    const box = await lock(v, new Uint8Array([1, 2, 3]));
    await expect(unlock(box, { passphrase: "wrong horse battery" })).rejects.toThrow(WRONG);
    await expect(unlock(box, {})).rejects.toBeInstanceOf(LockedError);
    const other = await newVault("another passphrase!", FAST);
    await expect(unlock(box, { vault: other })).rejects.toBeInstanceOf(LockedError);   // different salt: asks for the passphrase
    const bad = box.slice(); bad[bad.length - 1]! ^= 1;
    await expect(unlock(bad, { vault: v })).rejects.toThrow(WRONG);
    const newer = box.slice(); newer[4] = 9;
    await expect(unlock(newer, { vault: v })).rejects.toThrow(/newer version/);
    const crazy = box.slice(); new DataView(crazy.buffer).setUint32(5, 1);
    await expect(unlock(crazy, { passphrase: "correct horse battery" })).rejects.toThrow(/unusual settings/);
  });
  it("the stored key survives a restart; junk in storage is ignored", async () => {
    const v = await newVault("restart safe phrase", FAST);
    const back = await fromStored(JSON.parse(JSON.stringify(await toStored(v))));
    expect(back).not.toBeNull();
    const box = await lock(v, new Uint8Array([7, 7]));
    expect([...(await unlock(box, { vault: back }))]).toEqual([7, 7]);
    for (const junk of [null, 1, "x", { k: "a", s: "b", i: 1 }, { k: 5 }]) expect(await fromStored(junk)).toBeNull();
  });
});

describe("Drive backups: pack, upload, check", () => {
  const json = JSON.stringify({ format: "tab-lifeboat-backup", version: 1, exportedAt: "x", sessions: [{ id: "a", name: "కొత్త 🚀" }] });
  const meta = { name: driveFileName(NOW), appProperties: { format: "tab-lifeboat-backup", v: "1", sessions: "1", tabs: "1", device: "Chrome on Windows", hash: "h" } };
  const hash = async (t: string) => [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(t)))].map((b) => b.toString(16).padStart(2, "0")).join("");
  it("plain and locked backups round-trip through Drive and pass the restore check", async () => {
    const d = fakeDrive(); const v = await newVault("drive lock phrase", FAST);
    const plain = await upload(d.deps, await pack(json, null), meta);
    const locked = await upload(d.deps, await pack(json, v), { ...meta, appProperties: { ...meta.appProperties, enc: "aesgcm" } });
    expect(await verifyBackup(d.deps, plain.id, await hash(json), null)).toBe(true);
    expect(await verifyBackup(d.deps, locked.id, await hash(json), v)).toBe(true);
    expect(isLocked(d.files[1]!.bytes)).toBe(true);
    expect(await unpack(d.files[1]!.bytes, { passphrase: "drive lock phrase" })).toBe(json);
  });
  it("a damaged or different backup fails the check instead of being shown as good", async () => {
    const d = fakeDrive();
    const f = await upload(d.deps, await pack(json, null), meta);
    expect(await verifyBackup(d.deps, f.id, await hash(`${json} `), null)).toBe(false);
    d.files[0]!.bytes = d.files[0]!.bytes.slice(0, 10);   // cut short in transit
    expect(await verifyBackup(d.deps, f.id, await hash(json), null)).toBe(false);
  });
  it("offline during the check is 'try later', not 'bad backup'", async () => {
    const d = fakeDrive(); const f = await upload(d.deps, await pack(json, null), meta);
    d.failures.push("network", "network", "network", "network");
    await expect(verifyBackup(d.deps, f.id, await hash(json), null)).rejects.toMatchObject({ kind: "offline" });
  });
});

describe("Google sign-in on Edge, Brave, Opera (launchWebAuthFlow)", () => {
  const redirectUri = "https://abcdefghijklmnop.chromiumapp.org/";
  it("Chrome uses getAuthToken; Edge, Opera, Vivaldi and Brave use the web flow", () => {
    expect(needsWebFlow("Mozilla/5.0 (Windows NT 10.0) Chrome/131.0.0.0 Safari/537.36")).toBe(false);
    expect(needsWebFlow("Mozilla/5.0 (Windows NT 10.0) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0")).toBe(true);
    expect(needsWebFlow("Mozilla/5.0 Chrome/131.0.0.0 Safari/537.36 OPR/115.0")).toBe(true);
    expect(needsWebFlow("Mozilla/5.0 Chrome/131.0.0.0 Safari/537.36", true)).toBe(true);
  });
  it("asks only for the hidden app folder, never shows a window when not interactive", () => {
    const u = new URL(authUrl({ clientId: "123.apps.googleusercontent.com", redirectUri, scope: "https://www.googleapis.com/auth/drive.appdata", state: "s1", interactive: false }));
    expect(u.origin).toBe("https://accounts.google.com");
    expect(u.searchParams.get("scope")).toBe("https://www.googleapis.com/auth/drive.appdata");
    expect(u.searchParams.get("response_type")).toBe("token");
    expect(u.searchParams.get("prompt")).toBe("none");
    expect(new URL(authUrl({ clientId: "c", redirectUri, scope: "x", state: "s", interactive: true })).searchParams.get("prompt")).toBe("select_account");
  });
  it("accepts only our redirect with our state; reads the token and an early expiry", () => {
    const ok = parseRedirect(`${redirectUri}#access_token=fake-token-for-tests&expires_in=3599&state=s1`, { redirectUri, state: "s1", now: 0 });
    expect(ok).toEqual({ token: "fake-token-for-tests", exp: 3539_000 });
    expect(() => parseRedirect(`${redirectUri}#access_token=fake-token-for-tests&state=other`, { redirectUri, state: "s1" })).toThrow(/didn't finish/);
    expect(() => parseRedirect("https://evil.example/#access_token=fake-token-for-tests&state=s1", { redirectUri, state: "s1" })).toThrow(/didn't finish/);
    expect(() => parseRedirect(`${redirectUri}#error=access_denied&state=s1`, { redirectUri, state: "s1" })).toThrow(/cancelled/);
    expect(() => parseRedirect(`${redirectUri}#access_token=<script>&state=s1`, { redirectUri, state: "s1" })).toThrow(/didn't finish/);
    expect(() => parseRedirect("not a url", { redirectUri, state: "s1" })).toThrow(/didn't finish/);
  });
});

describe("Markdown / Arc import", () => {
  // Arc's export: one section per Space (resources.arc.net, read 12 Dec 2026). Folder nesting isn't documented, so
  // this sample also has folder headings and plain list items.
  const ARC = `# Arc Data Export

## Work
- [Jira board](https://acme.atlassian.net/jira/boards/1)
- [Docs](https://docs.google.com/document/d/abc/edit "Team doc")
### Launch folder
- [Figma](https://www.figma.com/file/xyz)
- <https://linear.app/acme/issue/K-12>

## Personal
* [YouTube – lofi](https://www.youtube.com/watch?v=jfKfPfyJRdk)
* [Wiki (bridge)](https://en.wikipedia.org/wiki/Bridge_(disambiguation))
* [Bad](javascript:alert(1))
- https://news.ycombinator.com/item?id=1, and more text.
`;
  it("Spaces become sessions, folders become tab groups, junk links are skipped", () => {
    expect(looksMarkdown(ARC)).toBe(true);
    const p = detectAndParse(ARC, NOW);
    expect(p.format).toBe("markdown-links");
    expect(p.sessions!.map((s) => s.name)).toEqual(["Work", "Personal"]);
    const work = p.sessions![0]!.windows[0]!;
    expect(work.tabs.map((t) => t.url)).toEqual(["https://acme.atlassian.net/jira/boards/1", "https://docs.google.com/document/d/abc/edit", "https://www.figma.com/file/xyz", "https://linear.app/acme/issue/K-12"]);
    expect(work.groups).toHaveLength(1); expect(work.groups[0]!.title).toBe("Launch folder");
    expect(work.tabs.filter((t) => t.groupKey === work.groups[0]!.key)).toHaveLength(2);
    const personal = p.sessions![1]!.windows[0]!.tabs;
    expect(personal.map((t) => t.url)).toEqual(["https://www.youtube.com/watch?v=jfKfPfyJRdk", "https://en.wikipedia.org/wiki/Bridge_(disambiguation)", "https://news.ycombinator.com/item?id=1"]);
    expect(personal[0]!.title).toBe("YouTube – lofi");
    expect(p.tabs).toBe(7); expect(p.skipped).toBe(1);
  });
  it("links before any heading land in 'Imported links'; a file with no web links is refused in plain English", () => {
    const p = parseMarkdown("- [A](https://a.test/)\n- [B](https://b.test/)\n", NOW);
    expect(p.sessions!.map((s) => s.name)).toEqual(["Imported links"]);
    expect(() => parseMarkdown("# Nothing\n- [x](ftp://old.test/)\n")).toThrow(/No web links found: 1/);
    expect(() => parseMarkdown("# Empty\n")).toThrow(/No links found/);
  });
  it("OneTab text and plain URL lists are not mistaken for Markdown", () => {
    expect(looksMarkdown("https://a.test | A\nhttps://b.test | B")).toBe(false);
    expect(detectAndParse("https://a.test | A\n", NOW).format).toBe("onetab-text");
  });
  it("hostile input: huge files hit the caps, never hang", () => {
    const many = `# S\n${"- [x](https://a.test/)\n".repeat(20_001)}`;
    expect(() => parseMarkdown(many, NOW)).toThrow(/20,000/);
  });
});

describe("new messages are known and checked", () => {
  it("drive-lock, drive-unlock and drive-verify pass the message gate; oversize passphrases don't", () => {
    for (const type of ["drive-lock", "drive-unlock", "drive-verify"]) expect(checkMsg({ type, text: "a passphrase here" })).toEqual({ type, text: "a passphrase here" });
    expect(checkMsg({ type: "drive-lock", text: 42 })).toBeNull();
  });
});
