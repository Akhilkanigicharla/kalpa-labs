// Designs kept with each code (24 Dec 2026): per code, copied to many, the owner's own for new codes and CSV uploads,
// logos stored once per account, bad colours and logos refused, other accounts can't read your logo.
import test from "node:test";
import assert from "node:assert/strict";
import { setup } from "./helpers.js";

// a real 1x1 PNG
const PNG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==";
const DESIGN = { fg: "#7a1f3d", bg: "#ffffff", eye: "#111111", dots: "rounded", eyes: "rounded", caption: " Scan  for our menu ", logo: PNG };
const send = async (call, m, p, key, body) => { const r = await call(m, p, { key, body }); return { status: r.status, json: await r.json() }; };

test("one code keeps its own design; another code keeps none; the list sends both back", async () => {
  const { signup, code, call, db } = setup();
  const key = await signup();
  const a = (await code(key, { target: "example.com/menu", label: "Menu" })).json;
  const b = (await code(key, { target: "example.com/offers", label: "Weekend offers" })).json;
  assert.equal(a.design, null);
  const r = await send(call, "PATCH", `/api/codes/${a.id}/design`, key, { design: DESIGN });
  assert.equal(r.status, 200);
  assert.equal(r.json.design.fg, "#7A1F3D");
  assert.equal(r.json.design.caption, "Scan for our menu");
  assert.match(r.json.design.logo, /^[0-9a-f]{64}$/, "the logo is kept once and named by its hash");
  const list = (await send(call, "GET", "/api/codes", key)).json.items;
  assert.equal(list.find((c) => c.id === a.id).design.caption, "Scan for our menu");
  assert.equal(list.find((c) => c.id === b.id).design, null, "a design never spreads to codes it wasn't given");
  const lg = await send(call, "GET", `/api/logos/${r.json.design.logo}`, key);
  assert.equal(lg.json.data, PNG);
  // the same logo again is not a second copy
  await send(call, "PATCH", `/api/codes/${b.id}/design`, key, { design: DESIGN });
  assert.equal(db.row("SELECT COUNT(*) AS n FROM logos").n, 1);
  // null clears it
  assert.equal((await send(call, "PATCH", `/api/codes/${a.id}/design`, key, { design: null })).json.design, null);
});

test("Pro: copy one design to chosen codes or to all; free accounts are told it's Pro", async () => {
  const { signup, code, call, makePro } = setup();
  const key = await signup();
  const ids = [];
  for (let i = 0; i < 3; i++) ids.push((await code(key, { target: `example.com/${i}`, label: `C${i}` })).json.id);
  assert.equal((await send(call, "POST", "/api/codes/design", key, { all: true, design: DESIGN })).status, 402);
  await makePro(key);
  const some = await send(call, "POST", "/api/codes/design", key, { ids: [ids[0], ids[2], "qr_notmine"], design: DESIGN });
  assert.equal(some.status, 200); assert.equal(some.json.changed, 2);
  const list = (await send(call, "GET", "/api/codes", key)).json.items;
  assert.equal(list.filter((c) => c.design).length, 2);
  const all = await send(call, "POST", "/api/codes/design", key, { all: true, design: { ...DESIGN, logo: some.json.design.logo } });
  assert.equal(all.json.changed, 3, "a stored logo can be named by its hash");
});

test("the owner's own design goes on new codes and on CSV uploads; a design sent with them wins", async () => {
  const { signup, code, call, makePro } = setup();
  const key = await signup(); await makePro(key);
  assert.equal((await send(call, "GET", "/api/me", key)).json.design, null);
  await send(call, "PATCH", "/api/me", key, { design: DESIGN });
  assert.equal((await send(call, "GET", "/api/me", key)).json.design.dots, "rounded");
  assert.equal((await code(key, { target: "example.com/new" })).json.design.caption, "Scan for our menu");
  assert.equal((await code(key, { target: "example.com/own", design: { fg: "#14532D" } })).json.design.fg, "#14532D");
  const up = await send(call, "POST", "/api/codes/bulk", key, { rows: [{ target: "example.com/a" }, { target: "example.com/b" }] });
  assert.equal(up.status, 201);
  assert.ok(up.json.created.every((c) => c.design && c.design.eyes === "rounded"));
  const up2 = await send(call, "POST", "/api/codes/bulk", key, { rows: [{ target: "example.com/c" }], design: null });
  assert.equal(up2.json.created[0].design, null, "an upload can ask for plain codes");
});

test("designs phones can't read, and pictures that aren't small PNGs, are refused with a reason", async () => {
  const { signup, code, call } = setup();
  const key = await signup();
  const { id } = (await code(key, { target: "example.com/x" })).json;
  const bad = async (design) => (await send(call, "PATCH", `/api/codes/${id}/design`, key, { design }));
  assert.equal((await bad({ fg: "#FFFFFF", bg: "#111111" })).json.error, "design_inverted");
  assert.equal((await bad({ fg: "#999999" })).json.error, "design_contrast");
  assert.equal((await bad({ eye: "#C0C0C0" })).json.error, "design_contrast");
  assert.equal((await bad({ logo: "data:image/svg+xml;base64,PHN2Zz4=" })).json.error, "logo_bad");
  assert.equal((await bad({ logo: "data:image/png;base64,aGVsbG8gd29ybGQ=" })).json.error, "logo_bad", "PNG bytes are checked, not just the label");
  assert.equal((await bad({ logo: "f".repeat(64) })).json.error, "logo_gone");
  assert.equal((await bad("plain")).json.error, "design_bad");
  const odd = await bad({ dots: "<script>", eyes: "x", caption: "a\u202eb\u0000c".padEnd(80, "z") });
  assert.equal(odd.status, 200);
  assert.equal(odd.json.design.dots, "square"); assert.equal(odd.json.design.eyes, "square");
  assert.equal([...odd.json.design.caption].length, 40); assert.ok(!/[\u202e\u0000]/.test(odd.json.design.caption));
});

test("a logo belongs to its account: another account gets a 404; deleting the account deletes its logos", async () => {
  const { signup, code, call, db } = setup();
  const k1 = await signup(), k2 = await signup();
  const { id } = (await code(k1, { target: "example.com/x" })).json;
  const h = (await send(call, "PATCH", `/api/codes/${id}/design`, k1, { design: DESIGN })).json.design.logo;
  assert.equal((await send(call, "GET", `/api/logos/${h}`, k2)).status, 404);
  const other = (await code(k2, { target: "example.com/y" })).json;
  assert.equal((await send(call, "PATCH", `/api/codes/${other.id}/design`, k2, { design: { logo: h } })).json.error, "logo_gone", "a hash from another account can't be borrowed");
  assert.equal((await send(call, "PATCH", `/api/codes/${id}/design`, k2, { design: DESIGN })).status, 404, "can't design someone else's code");
  await call("DELETE", "/api/me", { key: k1 });
  assert.equal(db.row("SELECT COUNT(*) AS n FROM logos WHERE hash = ?", h).n, 0);
});
