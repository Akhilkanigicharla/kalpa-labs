// Hacker checklist (12 Dec 2026, "redeem it 100 times"): Pro needs a key signed by Kalpa Labs, checked offline.
import { describe, expect, it } from "vitest";
// @ts-expect-error plain Node ESM tool without types
import { keygen, sign } from "../tools/licence.mjs";
import { GRACE_MS, LICENCE_TEXT, MAX_KEY, parseLicence, publicJwk, verifyLicence } from "../lib/licence";
import { checkMsg } from "../lib/messages";

const NOW = Date.UTC(2026, 11, 12);
const DAY = 864e5;

describe("signed Pro licence", async () => {
  const a = await keygen(), b = await keygen();
  const pub = publicJwk(a.publicLine), otherPub = publicJwk(b.publicLine);

  it("public key line is two base64url coordinates; anything else means licences are off", () => {
    expect(pub).toMatchObject({ kty: "EC", crv: "P-256" });
    expect(publicJwk("")).toBeNull();
    expect(publicJwk(undefined)).toBeNull();
    expect(publicJwk("nonsense")).toBeNull();
  });

  it("a key signed with our private key unlocks Pro: year, month and lifetime", async () => {
    for (const kind of ["year", "month", "lifetime"]) {
      const key = await sign(a.priv, { kind, id: "pay_ABC123", now: NOW });
      const r = await verifyLicence(key, pub, NOW + DAY);
      expect(r.ok, kind).toBe(true);
      if (r.ok) expect(r.licence.kind).toBe(kind);
    }
  });

  it("copy-paste spaces and line breaks don't matter", async () => {
    const key = await sign(a.priv, { kind: "year", id: "pay_ABC123", now: NOW });
    expect((await verifyLicence(` ${key.slice(0, 40)}\n${key.slice(40)} `, pub, NOW)).ok).toBe(true);
  });

  it("refuses a key signed by anyone else, a hand-made key and an edited payload", async () => {
    const theirs = await sign(b.priv, { kind: "lifetime", id: "pay_FAKE01", now: NOW });
    expect(await verifyLicence(theirs, pub, NOW)).toEqual({ ok: false, reason: "signature" });
    expect((await verifyLicence(theirs, otherPub, NOW)).ok).toBe(true); // sanity: it is a real signature, just not ours
    const year = await sign(a.priv, { kind: "year", id: "pay_ABC123", now: NOW });
    const [p, body, sig] = year.split(".");
    const edited = JSON.parse(Buffer.from(body as string, "base64url").toString());
    edited.kind = "lifetime"; edited.exp = null;   // "upgrade" my own key to lifetime
    const forged = `${p}.${Buffer.from(JSON.stringify(edited)).toString("base64url")}.${sig}`;
    expect(await verifyLicence(forged, pub, NOW)).toEqual({ ok: false, reason: "signature" });
    for (const junk of ["", "pro", "TLB1.abc.def", "TLB1..", `TLB1.${"A".repeat(MAX_KEY)}.x`, "TLB2.eyJ2IjoxfQ.AAAA"]) {
      expect((await verifyLicence(junk, pub, NOW)).ok, junk.slice(0, 20)).toBe(false);
    }
  });

  it("a timed key works until its end plus 3 days of grace, then says so", async () => {
    const key = await sign(a.priv, { kind: "month", id: "pay_ABC123", now: NOW });
    const exp = parseLicence(key)?.payload.exp as number;
    expect((await verifyLicence(key, pub, exp + GRACE_MS)).ok).toBe(true);
    expect(await verifyLicence(key, pub, exp + GRACE_MS + 1)).toEqual({ ok: false, reason: "expired" });
  });

  it("without a public key in the build, nothing unlocks and the message says keys open at launch", async () => {
    const key = await sign(a.priv, { kind: "lifetime", id: "pay_ABC123", now: NOW });
    expect(await verifyLicence(key, null, NOW)).toEqual({ ok: false, reason: "not-ready" });
    expect(LICENCE_TEXT["not-ready"]).toMatch(/goes on sale/);
  });

  it("the signer refuses bad input instead of making a strange key", async () => {
    await expect(sign(a.priv, { kind: "forever", id: "pay_ABC123" })).rejects.toThrow(/kind/);
    await expect(sign(a.priv, { kind: "year", id: "<script>" })).rejects.toThrow(/id/);
  });

  it("the background only accepts licence-set as a checked message", () => {
    expect(checkMsg({ type: "licence-set", text: "TLB1.x.y" })).toEqual({ type: "licence-set", text: "TLB1.x.y" });
    expect(checkMsg({ type: "licence-set", text: 42 })).toBeNull();
  });
});
