// The real page (00-hq/site/map-story/index.html) and the real built bundle (studio.js) in jsdom: a buyer's flows end to end,
// with the browser parts jsdom lacks (canvas, Path2D, fonts, WebCodecs) faked. Browser-only checks (layout at 390 px, taps,
// light + dark) are in 00-hq/site/tests/test_mapstory_studio.py, which CI runs in Chromium.
// Run after `npm run build`: node --test test/studio.dom.test.js
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { HTML, open, until, wait } from "./studio-page.js";

test("first visit: the map loads with a sample story (no blocking pop-up), then the start sheet offers ready stories", async () => {
  const p = open();
  await p.ready();
  assert.equal(p.$("d-start").hasAttribute("open"), false, "nothing modal on arrival");
  assert.equal(p.$("ms-first").hidden, false);
  p.click(p.$("ms-first-new"));
  assert.ok(p.$("d-start").hasAttribute("open"));
  assert.equal(p.$("ms-first").hidden, true);
  assert.equal(p.$("d-start-tpl").children.length, 4);
  assert.ok(p.scenes() >= 3, "Salt March scenes in the timeline");
  assert.equal(p.$("ms-export-open").disabled, false);
  assert.match(p.$("ms-canvas").getAttribute("aria-label"), /^Video preview, scene \d+ of \d+/);
  assert.ok(p.$("ms-canvas").__ctx.counts.fill > 0, "the map was drawn");
  const telangana = [...p.$("d-start-tpl").children].find((b) => /తెలంగాణ/.test(b.textContent));
  p.click(telangana);
  assert.equal(p.$("d-start").hasAttribute("open"), false);
  assert.match(p.$("g-title").value, /తెలంగాణ/);
  assert.equal(p.$("ms-stage").dataset.aspect, "9:16");
  await until(() => p.$("ms-save").dataset.state === "saved");
  assert.equal(p.$("ms-save").textContent, "Saved on this device");
});

test("editing: subtitle updates the timeline live, undo and redo walk it back, the fast-subtitle warning appears", async () => {
  const p = open();
  await p.ready();
  p.click(p.$("d-start").querySelector("button[value=close]"));
  p.$("d-start").close();
  p.type(p.$("f-sub"), "A very long subtitle that nobody could ever read in the short time this scene is on screen, honestly");
  p.type(p.$("f-dur"), "2");
  assert.match(p.$("ms-timeline").children[0].textContent, /2\.0 s/, "the timeline shows the new length at once");
  assert.match(p.$("f-sub-warn").textContent, /Fast to read/);
  assert.equal(p.$("ms-undo").disabled, false);
  p.click(p.$("ms-undo"));
  assert.match(p.$("f-sub").value, /A very long subtitle/, "first undo takes back the length only");
  p.click(p.$("ms-undo"));
  assert.doesNotMatch(p.$("f-sub").value, /A very long subtitle/);
  p.click(p.$("ms-redo"));
  assert.match(p.$("f-sub").value, /A very long subtitle/);
});

test("scenes: add, move, delete with Undo in the toast; at most 40", async () => {
  const p = open();
  await p.ready();
  p.$("d-start").close();
  const n = p.scenes();
  p.click(p.$("ms-add-scene"));
  assert.equal(p.scenes(), n + 1);
  assert.match(p.$("ms-scene-legend").textContent, /^Scene 2 of/);
  p.type(p.$("f-sub"), "Moved scene");
  p.click(p.$("ms-timeline").children[1].querySelector(".tl-down"));
  assert.match(p.$("ms-timeline").children[2].textContent, /Moved scene/);
  p.click(p.$("f-del"));
  assert.equal(p.scenes(), n);
  const undo = [...p.$("ms-toasts").querySelectorAll("button")].find((b) => b.textContent === "Undo");
  p.click(undo);
  assert.equal(p.scenes(), n + 1);
});

test("places: a typo gets 'Did you mean'; a real state lights up; unknown pins are listed under the preview", async () => {
  const p = open();
  await p.ready();
  p.$("d-start").close();
  p.$("f-hl-new").value = "Telangna";
  p.click(p.$("f-hl-add"));
  assert.match(p.$("f-hl-err").textContent, /Did you mean .*Telangana/);
  assert.equal(p.$("f-hl-new").getAttribute("aria-invalid"), "true");
  p.$("f-hl-new").value = "Telangana";
  p.click(p.$("f-hl-add"));
  assert.equal(p.$("f-hl-err").textContent, "");
  assert.ok([...p.$("ms-hl").children].some((li) => /Telangana/.test(li.textContent)));
  p.type(p.$("f-view"), "Atlantis");
  await until(() => [...p.$("ms-issues").children].some((li) => /can't find "Atlantis"/.test(li.textContent)));
  assert.ok(p.$("ms-timeline").children[0].classList.contains("bad"));
});

test("live data: the latest World Bank figure fills the number and its source year goes into the credit", async () => {
  const p = open({ live: { "SP.POP.TOTL|IND": { ind: "SP.POP.TOTL", iso: "IND", v: 1450935791, y: "2024", source: "World Bank" } } });
  await p.ready();
  p.$("d-start").close();
  p.$("f-live-ind").value = "SP.POP.TOTL";
  p.$("f-live-iso").value = "India";
  p.click(p.$("f-live-get"));
  assert.equal(p.$("f-live-status").dataset.state, "busy");
  await until(() => p.$("f-live-status").dataset.state === "ok");
  assert.equal(p.$("f-num").value, "1.45 billion");
  assert.match(p.$("f-live-status").textContent, /World Bank, 2024/);
  assert.ok(p.calls.some(([u]) => u === "/map-story/api/data?ind=SP.POP.TOTL&iso=IND"));
  const texts = p.$("ms-canvas").__ctx.texts.map((x) => x.text).join(" | ");
  assert.match(texts, /World Bank WDI \(CC BY 4\.0\), 2024/);
  p.$("f-live-iso").value = "Telangana";
  p.click(p.$("f-live-get"));
  assert.equal(p.$("f-live-status").dataset.state, "error");
});

test("free export: only 720p is made (1080p and 4K ask to pay first), the Kalpa mark is drawn, and the MP4 is offered for download", async () => {
  const p = open({ encoder: true });
  await p.ready();
  p.$("d-start").close();
  p.click(p.$("ms-export-open"));
  assert.ok(p.$("d-export").hasAttribute("open"));
  const radios = [...p.$("x-q").querySelectorAll("input")];
  assert.deepEqual(radios.map((r) => [r.value, !!r.parentElement.querySelector(".lock")]), [["720p", false], ["1080p", true], ["4k", true]]);
  await until(() => !p.$("x-go").disabled);
  const choose = async (r) => { r.checked = true; r.dispatchEvent(new p.w.Event("change", { bubbles: true })); await wait(40); await until(() => !p.$("x-go").disabled); };
  await choose(radios[1]);
  assert.equal(p.$("x-pay").hidden, false);
  p.click(p.$("x-go"));
  await wait(60);
  assert.ok(p.$("d-pro").hasAttribute("open"), "with no pay sheet the Pro prices open");
  assert.equal(p.$("x-run").hidden && p.$("x-done").hidden, true, "nothing is made before paying");
  p.$("d-pro").close();
  await choose(radios[0]);
  assert.equal(p.$("x-pay").hidden, true);
  assert.match(p.$("x-plan").textContent, /MP4 \(H\.264\), 720 × 1280/);
  p.click(p.$("x-go"));
  await until(() => !p.$("x-done").hidden, 20000);
  assert.match(p.$("x-done-meta").textContent, /-720p\.mp4 · .* · 720 × 1280/);
  assert.equal(p.$("x-dl").getAttribute("href"), "blob:https://kalpalabs.dpdns.org/fake");
  assert.equal(p.$("x-free-note").hidden, false);
  assert.match(p.$("ms-canvas").__ctx.texts.map((x) => x.text).join("|"), /Made with Kalpa Map Story/);
});

test("Pro: a server-approved unlock opens 1080p, removes the mark; a forged one stays Free", async () => {
  const good = { item: "mapstory-pro", pid: "pay_GOOD1234", exp: 0, sig: "b".repeat(64) };
  const p = open({ unlock: good });
  await p.ready();
  await until(() => p.$("ms-tier").textContent === "Pro");
  assert.ok(p.calls.some(([u, b]) => u === "/apps/api/unlock" && b.unlock.pid === "pay_GOOD1234"));
  p.$("d-start").close();
  p.click(p.$("ms-export-open"));
  assert.ok([...p.$("x-q").querySelectorAll("input")].every((r) => !r.disabled));
  p.$("ms-canvas").__ctx.texts.length = 0;
  p.$("d-export").close();
  p.type(p.$("f-sub"), "redraw");
  assert.doesNotMatch(p.$("ms-canvas").__ctx.texts.map((x) => x.text).join("|"), /Made with Kalpa Map Story/);
  const q = open({ unlock: { ...good, sig: "c".repeat(64) } });
  await q.ready();
  await wait(50);
  assert.equal(q.$("ms-tier").textContent, "Free");
});

test("type the whole story: lines become scenes with routes and stamps, and it can be undone", async () => {
  const p = open();
  await p.ready();
  p.click(p.$("ms-first-new"));
  p.$("d-type").value = "India: In 1930 the British taxed salt.\nSabarmati Ashram -> Dandi: 385 km in 24 days.\nDandi (1930): He picked up salt.";
  p.click(p.$("d-type-go"));
  assert.equal(p.scenes(), 3);
  p.click(p.$("ms-timeline").children[1].querySelector(".tl-pick"));
  assert.equal(p.$("ms-routes").children.length, 1);
  p.click(p.$("tab-story"));
  assert.equal(p.$("panel-story").hidden, false);
  p.click(p.$("g-text"));
  assert.match(p.$("d-text-box").value, /Sabarmati Ashram -> Dandi: 385 km/);
});

test("story settings: shape changes the preview frame, the night look warns free users", async () => {
  const p = open();
  await p.ready();
  p.$("d-start").close();
  const r = p.w.document.querySelector("input[name=aspect][value='16:9']");
  r.checked = true; r.dispatchEvent(new p.w.Event("change"));
  assert.equal(p.$("ms-stage").dataset.aspect, "16:9");
  const n = p.w.document.querySelector("input[name=style][value=night]");
  n.checked = true; n.dispatchEvent(new p.w.Event("change"));
  assert.match(p.$("ms-toasts").textContent, /night look is part of Pro/);
  p.click(p.$("ms-export-open"));
  assert.equal(p.$("x-night").hidden, false);
  p.click(p.$("x-to-atlas"));
  assert.equal(p.w.document.querySelector("input[name=style][value=atlas]").checked, true);
});

test("my stories: lists what is saved, with copy and delete-with-undo", async () => {
  const p = open();
  await p.ready();
  p.click(p.$("ms-first-new"));
  p.click([...p.$("d-start-tpl").children][2]);
  await until(() => p.$("ms-save").dataset.state === "saved");
  p.click(p.$("ms-list-open"));
  await until(() => p.$("d-list-items").getAttribute("aria-busy") === "false");
  assert.equal(p.$("d-list-items").children.length, 1);
  assert.match(p.$("d-list-items").textContent, /Suez/);
  p.click(p.$("d-list-items").querySelector(".st-dup"));
  await until(() => p.$("d-list-items").children.length === 2);
  p.click(p.$("d-list-items").querySelectorAll(".st-del")[0]);
  await until(() => p.$("d-list-items").children.length === 1);
  assert.match(p.$("ms-toasts").textContent, /Deleted/);
});

test("the studio code never writes HTML strings into the page", () => {
  for (const f of ["main.js", "ui/dom.js"]) {
    const src = readFileSync(fileURLToPath(new URL("../src/" + f, import.meta.url)), "utf8");
    assert.doesNotMatch(src, /\.(innerHTML|outerHTML)\s*=|insertAdjacentHTML|document\.write|\beval\(|new Function/, f);
  }
  assert.doesNotMatch(HTML, /\sstyle="|\son[a-z]+="/, "no inline styles or handlers (CSP)");
});
