// Signs in like Akhil, opens every tab on a phone and a computer, fails on any script error, blocked script or sideways scroll. Pictures go to OUT.
//   node 00-hq/office/tests/look.cjs seed.json OUT     (D3=/path/d3.min.js when the network can't reach the font and chart hosts)
const { chromium } = require("playwright-core"), fs = require("fs"), assert = require("assert");
(async () => {
  const [seed, out] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
  const { serve, KEYS } = await import("./local.mjs"); let said = "";
  const { server } = await serve(8791, JSON.parse(fs.readFileSync(seed, "utf8")), t => { said = t; }), at = "http://localhost:8791";
  const b = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME, args: ["--no-sandbox"] } : {}); let bad = 0;
  for (const [name, width, height, touch] of [["phone", 390, 844, true], ["computer", 1360, 900, false]]) {
    const ctx = await b.newContext({ viewport: { width, height }, hasTouch: touch, isMobile: touch, colorScheme: "light" }), p = await ctx.newPage(), errors = [];
    if (process.env.D3) await ctx.route("https://cdn.jsdelivr.net/**", r => r.fulfill({ contentType: "text/javascript", headers: { "access-control-allow-origin": "*" }, body: fs.readFileSync(process.env.D3) }));
    if (process.env.D3) await ctx.route(/fonts\.(googleapis|gstatic)\.com/, r => r.fulfill({ contentType: "text/css", body: "" }));
    p.on("pageerror", e => errors.push(String(e))); p.on("console", m => { if (m.type() === "error" && !/favicon\.ico$/.test(m.location().url)) errors.push(`${m.text()} ${m.location().url.replace(/door\/.*/, "door")}`); });   // Chrome asks for an icon by itself; the page has none
    assert.strictEqual((await p.goto(at + "/")).status(), 404, "a stranger sees nothing"); errors.length = 0;
    await p.goto(`${at}/door/${KEYS.DOOR}`); await p.screenshot({ path: `${out}/${name}-0-sign-in.png` });
    if (name === "phone") { await p.click("#send"); await p.waitForTimeout(400); await p.goto(at + /\/open#[0-9a-f]{64}/.exec(said)[0]); await p.click("#go"); }
    else { said = ""; const e = (await import("../auth.js")); await new Promise(r => setTimeout(r, 10)); void e; await p.waitForTimeout(61000); await p.click("#send"); await p.waitForTimeout(400); await p.fill("#code", /device: (\w{4} \w{4})/.exec(said)[1]); await p.click("form button"); }
    await p.waitForURL("**/ceo"); await p.waitForTimeout(2500);
    for (const tab of ["home", "workers", "n8n", "team", "work", "mkt", "game"]) {
      await p.click("#tab-" + tab); await p.waitForTimeout(500); await p.screenshot({ path: `${out}/${name}-ceo-${tab}.png`, fullPage: tab === "home" });
      if (await p.evaluate(() => document.documentElement.scrollWidth > screen.width + 1)) errors.push(tab + ": scrolls sideways");
    }
    await p.click("#tab-home"); await p.click("#now summary >> nth=8"); await p.waitForTimeout(300); await p.locator("#now").screenshot({ path: `${out}/${name}-ceo-plan.png` });
    await p.goto(at + "/game"); await p.waitForTimeout(1800);
    for (const tab of ["home", "map", "units", "agents", "plan"]) {
      await p.click(`[data-tab=${tab}]`); await p.waitForTimeout(700); await p.screenshot({ path: `${out}/${name}-game-${tab}.png`, fullPage: tab === "home" });
      if (tab === "home") { const t = await p.innerText("main, .wrap"); if (/day reached/.test(t)) errors.push("a passed date leads the game page"); if (t.indexOf("Launch road") < t.indexOf("Today's quest") && !/All quests complete/.test(t)) errors.push("the launch road stands above today's quest"); }
      if (await p.evaluate(() => document.documentElement.scrollWidth > screen.width + 1)) errors.push("game " + tab + ": scrolls sideways");
    }
    await p.click("[data-tab=units]"); await p.click('[data-unit="b4"]'); await p.click("#task-b4a summary"); await p.click('#task-b4a [data-set="done"]'); await p.waitForTimeout(900);
    const saved = await p.evaluate(() => fetch("/api/game").then(r => r.json()).then(g => g.status.find(x => x.id === "b4a").data));
    if (saved.s !== "done" || saved.by !== "akhil") errors.push("a tap on Done wasn't saved");
    console.log(name, errors.length ? errors.slice(0, 6) : "PASS"); bad += errors.length; await ctx.close();
  }
  await b.close(); server.close(); process.exit(bad ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
