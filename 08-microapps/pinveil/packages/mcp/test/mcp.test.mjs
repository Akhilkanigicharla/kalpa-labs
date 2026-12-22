// The MCP server through a real MCP client: in memory for the tools, over stdio for the entry point.
import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync, mkdirSync, readFileSync, existsSync, symlinkSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { InMemoryTransport } from "@modelcontextprotocol/sdk/inMemory.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
import { createServer } from "../src/server.js";
import { createFakeApi } from "../../testing/fake-api.mjs";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const API = "https://api.test/pinveil/api/v1";

async function connect(env = {}, fetchImpl) {
  const server = createServer({ env, fetch: fetchImpl });
  const [a, b] = InMemoryTransport.createLinkedPair();
  const client = new Client({ name: "test", version: "0" });
  await Promise.all([server.connect(a), client.connect(b)]);
  const callTool = async (name, args) => {
    const r = await client.callTool({ name, arguments: args });
    const t = r.content[0].text;
    let json = null;
    try { json = JSON.parse(t); } catch { /* markdown or message */ }
    return { error: !!r.isError, text: t, json };
  };
  return { client, call: callTool, close: () => client.close() };
}
const tmp = () => mkdtempSync(path.join(tmpdir(), "pv-mcp-"));

test("lists the five tools with schemas", async () => {
  const c = await connect();
  const { tools } = await c.client.listTools();
  assert.deepEqual(tools.map((t) => t.name).sort(), ["pinveil_add_to_project", "pinveil_check_integration", "pinveil_create_test_session", "pinveil_quickstart", "pinveil_verify"]);
  const q = tools.find((t) => t.name === "pinveil_quickstart");
  assert.ok(q.inputSchema.properties.framework.enum.includes("react"));
  await c.close();
});

test("quickstart: install lines, client + server snippets from the templates, and the rules", async () => {
  const c = await connect();
  const r = await c.call("pinveil_quickstart", { framework: "react" });
  assert.match(r.text, /npm install @kalpalabs\/pinveil\b/);
  assert.match(r.text, /PinVeilPad/);
  assert.match(r.text, /pv\.verify\(session\)/);
  assert.match(r.text, /never in browser code/i);
  const n = await c.call("pinveil_quickstart", { framework: "nextjs" });
  assert.match(n.text, /"use client";/);
  assert.match(n.text, /app\/api\/pinveil\/\[action\]\/route\.ts/);
  const bad = await c.client.callTool({ name: "pinveil_quickstart", arguments: { framework: "cobol" } });
  assert.ok(bad.isError);
  await c.close();
});

test("add_to_project: preview writes nothing; apply writes only new files inside the folder", async () => {
  const c = await connect();
  const dir = tmp();
  writeFileSync(path.join(dir, ".env.example"), "OTHER=1\n");
  mkdirSync(path.join(dir, "src/components"), { recursive: true });
  const prev = await c.call("pinveil_add_to_project", { folder: dir, framework: "react" });
  assert.equal(prev.json.applied, false);
  assert.match(prev.json.patch, /\+\+\+ b\/src\/components\/PinPad\.jsx/);
  assert.match(prev.json.patch, /\+PINVEIL_SECRET_KEY=pv_secret_test_your_key_here/);
  assert.ok(!existsSync(path.join(dir, "src/components/PinPad.jsx")), "preview wrote nothing");
  assert.equal(readFileSync(path.join(dir, ".env.example"), "utf8"), "OTHER=1\n");
  const done = await c.call("pinveil_add_to_project", { folder: dir, framework: "react", apply: true });
  assert.deepEqual(done.json.results.map((x) => x.status), ["created", "created", "appended"]);
  assert.match(readFileSync(path.join(dir, "pinveil/server.mjs"), "utf8"), /pv\.verify/);
  assert.equal(readFileSync(path.join(dir, ".env.example"), "utf8"), "OTHER=1\nPINVEIL_SECRET_KEY=pv_secret_test_your_key_here\n");
  // second run: never overwrites, nothing to append
  writeFileSync(path.join(dir, "src/components/PinPad.jsx"), "mine");
  const again = await c.call("pinveil_add_to_project", { folder: dir, framework: "react", apply: true });
  assert.ok(again.json.results.every((x) => x.status.startsWith("skipped")));
  assert.equal(readFileSync(path.join(dir, "src/components/PinPad.jsx"), "utf8"), "mine");
  rmSync(dir, { recursive: true, force: true });
  await c.close();
});

test("add_to_project: refuses relative folders, missing folders, and symlinks that leave the folder", async () => {
  const c = await connect();
  assert.ok((await c.call("pinveil_add_to_project", { folder: "relative/path", framework: "react" })).error);
  assert.ok((await c.call("pinveil_add_to_project", { folder: "/no/such/folder/pv", framework: "react" })).error);
  const dir = tmp(), outside = tmp();
  symlinkSync(outside, path.join(dir, "src"));
  const r = await c.call("pinveil_add_to_project", { folder: dir, framework: "react", apply: true });
  assert.ok(r.error, "src is a link to another folder");
  assert.match(r.text, /link/);
  assert.ok(!existsSync(path.join(outside, "components")));
  rmSync(dir, { recursive: true, force: true }); rmSync(outside, { recursive: true, force: true });
  await c.close();
});

test("test sessions: refuses a missing or live key; creates and verifies with a test key", async () => {
  const fake = createFakeApi();
  const none = await connect({}, fake.fetch);
  assert.match((await none.call("pinveil_create_test_session", { user: "u1" })).text, /Set PINVEIL_SECRET_KEY/);
  await none.close();
  const live = await connect({ PINVEIL_SECRET_KEY: "pv_secret_live_FAKE_TEST_ONLY_0001", PINVEIL_API_BASE: API }, fake.fetch);
  const lr = await live.call("pinveil_create_test_session", { user: "u1", pin: "4071" });
  assert.ok(lr.error); assert.match(lr.text, /live key/);
  assert.ok((await live.call("pinveil_verify", { session: "ses_abcdefghijkl" })).error);
  assert.equal(fake.calls.length, 0, "a live key never reaches the API");
  await live.close();

  const c = await connect({ PINVEIL_SECRET_KEY: fake.secretKey, PINVEIL_API_BASE: API }, fake.fetch);
  const s = await c.call("pinveil_create_test_session", { user: "tester", mode: "shuffle", pin: "4071" });
  assert.ok(!s.error, s.text);
  assert.match(s.json.session, /^ses_/);
  assert.ok(s.json.token);
  const early = await c.call("pinveil_verify", { session: s.json.session });
  assert.ok(early.error); assert.match(early.text, /Not finished/);
  const st = fake.session(s.json.session);
  for (const d of "4071") await fake.handle("POST", "/tap", {}, JSON.stringify({ s: s.json.session, t: s.json.token, slot: st.layout.indexOf(d) }));
  const v = await c.call("pinveil_verify", { session: s.json.session });
  assert.equal(v.json.result, "match");
  const weak = await c.call("pinveil_create_test_session", { user: "tester", pin: "1234" });
  assert.ok(weak.error); assert.match(weak.text, /weak_pin/);
  await c.close();
});

test("check_integration: finds the three mistakes and passes the shipped templates", async () => {
  const c = await connect();
  const bad = tmp();
  mkdirSync(path.join(bad, "src/components"), { recursive: true });
  writeFileSync(path.join(bad, "src/components/Pad.jsx"), `import { PinVeilPad } from "@kalpalabs/pinveil/react";
const KEY = "pv_secret_live_FAKEFAKEFAKEFAKE";
export default () => <PinVeilPad session={s} token={t} onDone={() => { setVerified(true); router.push("/account"); }} />;
`);
  writeFileSync(path.join(bad, ".env.local"), "NEXT_PUBLIC_PINVEIL_SECRET_KEY=x\n");
  const r = await c.call("pinveil_check_integration", { folder: bad });
  const rules = r.json.findings.map((f) => f.rule).sort();
  assert.deepEqual(rules, ["missing-server-verify", "secret-key-in-client", "secret-key-in-public-env", "trusts-browser-done"]);
  assert.equal(r.json.ok, false);
  assert.ok(!r.text.includes("pv_secret_live_FAKEFAKEFAKEFAKE"), "the key is masked in the report");
  const keyFinding = r.json.findings.find((f) => f.rule === "secret-key-in-client");
  assert.equal(keyFinding.file, "src/components/Pad.jsx");
  assert.equal(keyFinding.line, 2);

  // the files pinveil_add_to_project writes are clean
  for (const fw of ["react", "nextjs", "vue", "svelte", "html", "flask"]) {
    const good = tmp();
    await c.call("pinveil_add_to_project", { folder: good, framework: fw, apply: true });
    const g = await c.call("pinveil_check_integration", { folder: good });
    assert.deepEqual(g.json.findings, [], fw + " templates pass the check");
    assert.equal(g.json.uses_pad, true, fw);
    rmSync(good, { recursive: true, force: true });
  }
  rmSync(bad, { recursive: true, force: true });
  await c.close();
});

test("stdio entry point answers an MCP client", async () => {
  const transport = new StdioClientTransport({ command: process.execPath, args: [path.join(HERE, "../src/index.js")], env: { PATH: process.env.PATH }, stderr: "ignore" });
  const client = new Client({ name: "stdio-test", version: "0" });
  await client.connect(transport);
  const { tools } = await client.listTools();
  assert.equal(tools.length, 5);
  assert.equal(client.getServerVersion().name, "pinveil");
  await client.close();
});

test("pen test 22 Dec 2026: API calls never follow a redirect (the test key stays put); add_to_project refuses paths that leave the folder", async () => {
  const inits = [];
  const bouncing = async (url, init) => { inits.push(init); return new Response("", { status: 302, headers: { location: "https://evil.test/" } }); };
  const c = await connect({ PINVEIL_SECRET_KEY: "pv_secret_test_FAKE_TEST_ONLY_0001", PINVEIL_API_BASE: API }, bouncing);
  const r = await c.call("pinveil_create_test_session", { user: "u1" });
  assert.ok(r.error, r.text);
  assert.ok(inits.length > 0 && inits.every((i) => i.redirect === "manual"));
  for (const folder of ["relative/path", "/", "/definitely/not/here/" + Date.now()]) {
    const w = await c.call("pinveil_add_to_project", { folder, framework: "express", apply: true });
    assert.ok(w.error, folder + ": " + w.text);
  }
  await c.close();
  const { inside } = await import("../src/fsguard.js");
  const root = mkdtempSync(path.join(tmpdir(), "pv-guard-"));
  for (const bad of ["../x", "a/../../x", "/etc/passwd", "a\0b", ""]) assert.throws(() => inside(root, bad), bad);
  mkdirSync(path.join(root, "real")); symlinkSync("/tmp", path.join(root, "link"));
  assert.throws(() => inside(root, "link/x"), /link/);
  assert.ok(inside(root, "real/x").startsWith(root + path.sep));
  rmSync(root, { recursive: true, force: true });
});
