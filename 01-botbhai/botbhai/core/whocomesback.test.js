// A103 tests. Run: node core/whocomesback.test.js
const assert = require("assert");
const W = require("./whocomesback.js");
let n = 0; const ok = (name, fn) => { fn(); n++; console.log("  ✓", name); };
const ID = "6f1c2b9e-3a4d-4e5f-8a7b-1c2d3e4f5a6b";
console.log("Who comes back (Umami) tests");
ok("tag: own https host, website id, DNT on, search strings never sent", () => {
  const t = W.umamiTag({ host: "https://stats.skyline.in/", websiteId: ID, domains: ["homes.skyline.in"] });
  assert.ok(t.includes('src="https://stats.skyline.in/script.js"'));
  assert.ok(t.includes(`data-website-id="${ID}"`) && t.includes('data-do-not-track="true"') && t.includes('data-exclude-search="true"'));
  assert.ok(t.includes('data-domains="homes.skyline.in"'));
  assert.ok(!/googletagmanager|facebook|fbq|gtag/i.test(t));
});
ok("tag: localhost http allowed for tests only", () => {
  assert.ok(W.umamiTag({ host: "http://localhost:3000", websiteId: ID }).includes("http://localhost:3000/script.js"));
});
ok("tag: hostile or wrong input is refused", () => {
  const bad = [
    { host: "http://stats.example.in", websiteId: ID },            // plain http
    { host: "javascript:alert(1)", websiteId: ID },
    { host: "https://u:p@stats.example.in", websiteId: ID },        // login in URL
    { host: "not a url", websiteId: ID },
    { host: "https://stats.example.in", websiteId: '1" onload="x' }, // attribute break-out
    { host: "https://stats.example.in", websiteId: "" },
    { host: "https://stats.example.in", websiteId: ID, domains: ['a.in" onerror="x'] },
    { host: "https://stats.example.in", websiteId: ID, domains: ["x".repeat(300) + ".in"] },
  ];
  for (const b of bad) assert.throws(() => W.umamiTag(b), undefined, JSON.stringify(b));
  assert.throws(() => W.umamiTag(null));
});
ok("tag: host path and query are dropped (origin only)", () => {
  assert.ok(W.umamiTag({ host: "https://stats.example.in/x?y=<b>", websiteId: ID }).includes('src="https://stats.example.in/script.js"'));
});
ok("note: 5 languages, says no cookies, filled in, escaped", () => {
  assert.deepStrictEqual(W.LANGS, ["en", "te", "hi", "tenglish", "hinglish"]);
  for (const l of W.LANGS) {
    const h = W.privacyNote(l, "Sri <Sai> Homes 🏠", "+91 90000 00000");
    assert.ok(h.includes("Sri &lt;Sai&gt; Homes 🏠") && h.includes("+91 90000 00000") && !h.includes("{"), l);
    assert.ok(/Umami/.test(h), l);
    assert.ok(W.NOTE[l].split(/\s+/).length <= 60, l + " ≤ 60 words");
  }
  assert.ok(/No cookies/.test(W.privacyNote("en")) && W.privacyNote("te").includes('lang="te"'));
  assert.ok(W.privacyNote("fr").includes('lang="en"') && W.privacyNote("en").includes("This business"));
});
ok("test page: noindex, tag + note present", () => {
  const p = W.testPage({ host: "http://localhost:3000", websiteId: ID, biz: "Skyline" });
  assert.ok(p.includes('name="robots" content="noindex"') && p.includes("data-website-id") && p.includes('id="kl-privacy"'));
});
console.log(`${n} passed`);
