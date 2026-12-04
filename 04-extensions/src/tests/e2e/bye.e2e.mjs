import { chromium } from "playwright";
const b = await chromium.launch(); let bad = 0;
for (const l of ["ro","es","de","fr","pt","hi","en","xx"]) for (const scheme of ["light","dark"]) {
  const p = await b.newPage({ viewport: { width: 390, height: 844 }, colorScheme: scheme });
  const errs = []; p.on("pageerror", (e) => errs.push(e.message)); p.on("console", (m) => m.type() === "error" && errs.push(m.text()));
  let sent = null; await p.route("https://eu.i.posthog.com/**", (r) => { sent = JSON.parse(r.request().postData()); r.fulfill({ status: 200, body: "{}" }); });
  await p.goto(`${process.env.SITE || "http://127.0.0.1:8767"}/uninstall.html?v=0.7.0&d=3&l=${l}`);
  const r = await p.evaluate(() => ({ lang: document.documentElement.lang, h1: document.querySelector("h1").textContent, wide: document.documentElement.scrollWidth, left: [...document.querySelectorAll("[data-t]")].filter((e) => /^(Sorry|Why did|It didn|Send$|Anything)/.test(e.textContent)).length, small: [...document.querySelectorAll("label.opt, button, a")].filter((e) => { const b = e.getBoundingClientRect(); return b.height && b.height < 44; }).length }));
  await p.click("#send"); const msg = await p.textContent("#msg");
  await p.check("input[value=slow]"); await p.click("#send"); await p.waitForSelector("#thanks:not([hidden])");
  const gone = await p.evaluate(() => getComputedStyle(document.getElementById("bye")).display === "none");
  const ok = gone && errs.length === 0 && r.wide <= 390 && (["en","xx"].includes(l) ? r.lang === "en" : r.lang === l && r.left === 0) && msg.length > 5 && sent?.batch[0].properties.reason === "slow" && sent.batch[0].properties.page_lang === r.lang;
  if (!ok) { bad++; console.log("FAIL", l, scheme, JSON.stringify(r), errs, msg); } else if (scheme === "light") console.log("ok", l, r.h1, "|", msg, "| small taps:", r.small);
  if (l === "hi" && scheme === "dark") await p.screenshot({ path: "/tmp/bye-hi.png" });
  await p.close();
}
await b.close(); process.exit(bad ? 1 : 0);
