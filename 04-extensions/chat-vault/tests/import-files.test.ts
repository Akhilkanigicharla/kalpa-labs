// Dropped files of every kind: Google Takeout zips with pictures (fast, pictures never unpacked), localized folder names,
// Google's index-only zip, ChatGPT's split files, single wrong files with a fixable hint, .tgz, damaged zips.
import { readFileSync } from "node:fs";
import { gzipSync, strToU8, zipSync } from "fflate";
import { describe, expect, it } from "vitest";
import { classify, importBytes, importFile, importSource } from "../lib/import-files";
import { fromBytes, listEntries } from "../lib/zip-stream";

const fx = (n: string) => new Uint8Array(readFileSync(new URL(`./fixtures/exports/${n}`, import.meta.url)));
const GEMINI = fx("gemini-takeout-synthetic.json");
/** Pseudo-random bytes (a photo does not compress), without Math.random so runs are the same. */
function noise(n: number, seed: number) { const b = new Uint8Array(n); let x = seed || 1; for (let i = 0; i < n; i++) { x ^= x << 13; x ^= x >>> 17; x ^= x << 5; b[i] = x & 255; } return b; }
/** The owner's real layout: Takeout/My Activity/Gemini Apps/MyActivity.json plus 57 pictures, about 12 MB. */
function takeoutZip(folder = "Takeout/My Activity/Gemini Apps", file = "MyActivity.json") {
  const files: Record<string, Uint8Array> = { [`${folder}/${file}`]: GEMINI };
  for (let i = 0; i < 57; i++) files[`${folder}/image_${i}-${(i * 7919).toString(16)}.${i % 3 ? "jpg" : "png"}`] = noise(205_000, i + 1);
  return zipSync(files, { level: 0 });
}
/** Counts what is read from the "disk", to prove pictures are passed over. */
function counted(bytes: Uint8Array) { const src = fromBytes(bytes); let n = 0; return { src: { size: src.size, read: (s: number, e: number) => { n += e - s; return src.read(s, e); } }, get read() { return n; } }; }

describe("Google Takeout (Gemini)", () => {
  it("a 12 MB zip with 57 pictures: chats found fast, pictures counted but never read", async () => {
    const zip = takeoutZip();
    expect(zip.byteLength).toBeGreaterThan(11_500_000);
    const c = counted(zip);
    const t0 = performance.now();
    const r = await importSource("takeout-20261223T101500Z-001.zip", c.src);
    const ms = performance.now() - t0;
    console.log(`Gemini-like Takeout zip, ${(zip.byteLength / 1e6).toFixed(1)} MB: ${ms.toFixed(0)} ms, ${(c.read / 1e3).toFixed(0)} kB read`);
    expect(ms).toBeLessThan(1500);
    expect(c.read).toBeLessThan(200_000);   // the table of contents and MyActivity.json, nothing else
    expect(r.media).toBe(57);
    expect(r.format).toBe("Gemini (Google Takeout)");
    expect(r.hints).toEqual([]);
    const byUrl = new Map(r.chats.map((x) => [x.url, x]));
    const plant = byUrl.get("https://gemini.google.com/app/3f2a9c41d7b0e815")!;
    expect(plant.messages.map((m) => m.role[0]).join("")).toBe("uauaua");
    expect(plant.messages[0]!.text).toBe("What plant is this?\n\n(1 image: IMG_0142-7f3a.jpg)");
    expect(plant.messages[0]!.parts).toEqual([{ kind: "image", title: "IMG_0142-7f3a.jpg" }]);
    expect(plant.messages[4]!.text).toMatch(/\(2 images: leaf-a-91c2\.png, leaf-b-44de\.png\)$/);
    const hike = byUrl.get("https://gemini.google.com/app/8c1e44b2a90f6d37")!;
    expect(hike.messages.map((m) => m.text.slice(0, 18))).toEqual(["What should I pack", "Pack a waterproof ", "Make that a checkli", "Here is a checklis", "**Canvas: Rainy hik"].map((s) => s.slice(0, 18)));
    // no chat link in the file: one chat per sitting, linked to the Gemini app
    const unlinked = r.chats.filter((x) => x.url === "https://gemini.google.com/app");
    expect(unlinked.map((x) => x.title).sort()).toEqual(["Draw a lighthouse at dusk", "Write a haiku about winter mornings"]);
    expect(r.chats.flatMap((x) => x.messages).some((m) => /Gave feedback|Used Gemini|Selected a Gem/.test(m.text))).toBe(false);
  });
  it("finds MyActivity.json at any depth and in other languages, by what is inside, not by its name", async () => {
    const cases: [string, string][] = [
      ["Takeout/Meine Aktivitäten/Gemini-Apps", "MeineAktivitäten.json"],
      ["Takeout/Mi actividad/Aplicaciones de Gemini", "MiActividad.json"],
      ["Takeout/Mon activité/Applications Gemini", "MonActivité.json"],
      ["export/deep/er/Takeout 2/My Activity/Gemini Apps", "My Activity.json"],
    ];
    for (const [folder, file] of cases) {
      const localized = new TextEncoder().encode(new TextDecoder().decode(GEMINI).replaceAll('"Gemini Apps"', '"Applications Gemini"'));
      const r = await importBytes("t.zip", zipSync({ [`${folder}/${file}`]: localized, [`${folder}/a.jpg`]: noise(10, 3) }));
      expect(r.chats.length, folder).toBe(4);
      expect(r.media).toBe(1);
    }
  });
  it("the small zip that holds only archive_browser.html is explained", async () => {
    const zip = zipSync({ "Takeout/archive_browser.html": strToU8("<html><title>Takeout archive</title>Your Google data archive</html>") });
    const r = await importBytes("takeout-20261223T101500Z-002.zip", zip);
    expect(r.chats).toHaveLength(0);
    expect(r.hints).toEqual(["archive-browser"]);
    expect(importFile("archive_browser.html", strToU8("<html>index</html>")).hints).toEqual(["archive-browser"]);
  });
  it("a Takeout part with only pictures, and a Takeout with no Gemini activity, say what to do", async () => {
    const pics = await importBytes("takeout-003.zip", zipSync({ "Takeout/My Activity/Gemini Apps/x.jpg": noise(50, 2) }));
    expect(pics.hints).toEqual(["media-only"]);
    const search = [{ header: "Search", title: "Searched for weather", time: "2026-12-01T00:00:00Z", products: ["Search"] }];
    const none = await importBytes("t.zip", zipSync({ "Takeout/My Activity/Search/MyActivity.json": strToU8(JSON.stringify(search)) }));
    expect(none.hints).toContain("no-gemini");
  });
  it("Gemini HTML inside a Takeout zip is read; other Google products' pages are not opened", async () => {
    const html = fx("gemini-agentsview.html");
    const r = await importBytes("t.zip", zipSync({ "Takeout/My Activity/Gemini Apps/MyActivity.html": html, "Takeout/My Activity/Search/MyActivity.html": strToU8("<html>search</html>") }));
    expect(r.format).toBe("Gemini (Google Takeout)");
    expect(r.skipped).toBe(0);
    expect(classify("Takeout/My Activity/Search/MyActivity.html")).toBe("other");
    expect(classify("Takeout/Mon activité/Applications Gemini/MonActivité.html")).toBe("html");
  });
  it(".tgz from Takeout: pictures stream past, the activity file is kept", async () => {
    const tar = tarOf({ "Takeout/My Activity/Gemini Apps/MyActivity.json": GEMINI, "Takeout/My Activity/Gemini Apps/p.jpg": noise(300_000, 9) });
    const r = await importBytes("takeout.tgz", gzipSync(tar));
    expect(r.chats.length).toBe(4);
    expect(r.media).toBe(1);
  });
});

describe("other exports and wrong files", () => {
  it("ChatGPT split files (conversations-000.json, -001.json) in one zip, read piece by piece", async () => {
    const zip = zipSync({ "conversations-000.json": fx("chatgpt-dfir.json"), "conversations-001.json": fx("chatgpt-dfir-001.json"), "user.json": strToU8("{}"), "user_settings.json": strToU8("[]"), "chat.html": strToU8("<html></html>") });
    const seen: number[] = [];
    const r = await importBytes("export.zip", zip, (d, t) => seen.push(d / t));
    expect(r.format).toBe("ChatGPT");
    expect(r.chats.map((c) => c.siteChatId)).toContain("conv-gpt-0003");
    expect(r.hints).toEqual(["split-chatgpt"]);
    expect(r.skipped).toBe(0);
    expect(seen.at(-1)).toBe(1);
  });
  it("single wrong files get a fixable hint", () => {
    expect(importFile("user.json", strToU8('{"id":"u"}')).hints).toEqual(["account-file"]);
    expect(importFile("chat.html", strToU8("<html><script>var jsonData=[]</script></html>")).hints).toEqual(["chatgpt-viewer"]);
    expect(importFile("notes.json", strToU8('{"a":1}')).skippedFiles[0]!.why).toMatch(/not a chat export/);
    expect(importFile("half.json", strToU8('[{"mapping":')).skippedFiles[0]!.why).toMatch(/cut short/);
  });
  it("a damaged zip says so instead of failing", async () => {
    const zip = zipSync({ "conversations.json": fx("chatgpt-dfir.json") });
    expect((await importBytes("bad.zip", zip.subarray(0, zip.length - 30))).hints).toEqual(["damaged"]);
  });
  it("reads ZIP64-free table of contents with names in UTF-8", async () => {
    const list = await listEntries(fromBytes(zipSync({ "Mon activité/MonActivité.json": strToU8("[]") })));
    expect(list[0]!.name).toBe("Mon activité/MonActivité.json");
  });
});

/** A tiny ustar writer for the tests (names up to 100 characters). */
function tarOf(files: Record<string, Uint8Array>): Uint8Array {
  const blocks: Uint8Array[] = [];
  for (const [name, data] of Object.entries(files)) {
    const h = new Uint8Array(512);
    h.set(new TextEncoder().encode(name).subarray(0, 100), 0);
    const put = (s: string, at: number) => h.set(strToU8(s), at);
    put("0000644\0", 100); put("0000000\0", 108); put("0000000\0", 116);
    put(`${data.length.toString(8).padStart(11, "0")}\0`, 124); put("00000000000\0", 136);
    h[156] = 48; put("ustar\0", 257); put("00", 263);
    put("        ", 148);
    const sum = h.reduce((a, b) => a + b, 0);
    put(`${sum.toString(8).padStart(6, "0")}\0 `, 148);
    blocks.push(h, data, new Uint8Array((512 - (data.length % 512)) % 512));
  }
  blocks.push(new Uint8Array(1024));
  const out = new Uint8Array(blocks.reduce((n, b) => n + b.length, 0));
  let o = 0;
  for (const b of blocks) { out.set(b, o); o += b.length; }
  return out;
}
