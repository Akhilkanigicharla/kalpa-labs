// The export button for a free user, at every size and in every style: it always works. Either it makes the video, or it opens the
// pay sheet and says why. (Found by a second reader, 2 Jan 2027: 720p with the night look left the button dead.)
import test from "node:test";
import assert from "node:assert/strict";
import { open, until, wait } from "./studio-page.js";

const SIZES = ["720p", "1080p", "4k"], STYLES = ["atlas", "night"];
const PRO = { item: "mapstory-pro", pid: "pay_ABCDEFGH12345", exp: 0, sig: "b".repeat(64) };
const pick = (p, el) => { el.checked = true; el.dispatchEvent(new p.w.Event("change", { bubbles: true })); };
async function exporting({ size, style, unlock = null, sheet = true }) {
  const p = open({ encoder: true, unlock }), asked = [];
  if (sheet) p.w.KalpaPay = { open: (o) => asked.push(o), resume: async () => null };
  await p.ready();
  if (unlock) await until(() => p.$("ms-tier").textContent === "Pro");
  pick(p, p.w.document.querySelector(`input[name=style][value=${style}]`));
  p.click(p.$("ms-export-open"));
  await until(() => p.w.document.querySelector(`input[name=quality][value="${size}"]`));
  pick(p, p.w.document.querySelector(`input[name=quality][value="${size}"]`));
  await wait(40);
  return { p, asked };
}
const live = (p) => until(() => !p.$("x-go").disabled, 1500).then(() => true, () => false);

for (const style of STYLES) for (const size of SIZES) {
  const paid = size !== "720p" || style === "night";
  test(`free, ${style}, ${size}: the button ${paid ? "opens the pay sheet" : "makes the video"}`, async () => {
    const { p, asked } = await exporting({ size, style });
    assert.equal(await live(p), true, "the button can be pressed");
    assert.equal(p.$("x-pay").hidden, !paid, "the line about paying shows only when paying comes next");
    assert.equal(p.$("x-night").hidden, style !== "night", "the night look is named as the reason");
    if (paid) assert.match(p.$("x-pay").textContent, size === "720p" ? /^You pay once/ : /^This size is part of Pro\. You pay once/);
    p.click(p.$("x-go"));
    if (!paid) { await until(() => !p.$("x-done").hidden); assert.equal(asked.length, 0); return; }
    await until(() => asked.length === 1);
    assert.equal(asked[0].want.quality, size);
    assert.equal(p.$("x-run").hidden, true, "no video is made before the payment");
    p.w.close();
  });
}
test("Pro, night, 720p and 1080p: the video is made, nothing to pay", async () => {
  for (const size of ["720p", "1080p"]) {
    const { p, asked } = await exporting({ size, style: "night", unlock: PRO });
    assert.equal(await live(p), true); assert.equal(p.$("x-pay").hidden, true); assert.equal(p.$("x-night").hidden, true);
    p.click(p.$("x-go")); await until(() => !p.$("x-done").hidden); assert.equal(asked.length, 0); p.w.close();
  }
});
test("free, night, 720p, where the pay sheet can't load: the button opens the Pro page with its price links", async () => {
  const { p } = await exporting({ size: "720p", style: "night", sheet: false });
  assert.equal(await live(p), true); p.click(p.$("x-go"));
  await until(() => p.$("d-pro").open || p.$("d-pro").hasAttribute("open")); assert.equal(p.$("x-run").hidden, true);
});
test("free, night, 720p: switching to the atlas look makes it free again", async () => {
  const { p, asked } = await exporting({ size: "720p", style: "night" });
  p.click(p.$("x-to-atlas")); await live(p); assert.equal(p.$("x-pay").hidden, true);
  p.click(p.$("x-go")); await until(() => !p.$("x-done").hidden); assert.equal(asked.length, 0);
});
