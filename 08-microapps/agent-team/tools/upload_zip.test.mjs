// The upload guard for the sold zip: only a clean, correctly named template zip may reach Netlify Blobs.
// node --test 08-microapps/agent-team/tools/upload_zip.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { deflateRawSync } from "node:zlib";
import { problems, zipNames } from "./upload_zip.mjs";

function zip(files) {   // a minimal stored zip, enough for the central-directory reader
  const parts = [], central = [];
  let off = 0;
  for (const [name, text] of files) {
    const data = Buffer.from(text), nm = Buffer.from(name), h = Buffer.alloc(30);
    h.writeUInt32LE(0x04034b50, 0); h.writeUInt32LE(data.length, 18); h.writeUInt32LE(data.length, 22); h.writeUInt16LE(nm.length, 26);
    parts.push(h, nm, data);
    const c = Buffer.alloc(46);
    c.writeUInt32LE(0x02014b50, 0); c.writeUInt32LE(data.length, 20); c.writeUInt32LE(data.length, 24); c.writeUInt16LE(nm.length, 28); c.writeUInt32LE(off, 42);
    central.push(c, nm);
    off += 30 + nm.length + data.length;
  }
  const cd = Buffer.concat(central), e = Buffer.alloc(22);
  e.writeUInt32LE(0x06054b50, 0); e.writeUInt16LE(files.length, 8); e.writeUInt16LE(files.length, 10); e.writeUInt32LE(cd.length, 12); e.writeUInt32LE(off, 16);
  return Buffer.concat([...parts, cd, e]);
}
const GOOD = ["README.md", "LICENSE.md", "agents/runner.py", "docs/index.html"].map((f) => ["agent-team-template/" + f, "x"]);

test("a clean zip with the right name passes", () => {
  const z = zip(GOOD);
  assert.deepEqual(zipNames(z).length, 4);
  assert.deepEqual(problems("/tmp/agent-team-template-v1.0.0.zip", z), []);
});

test("wrong name, caches, logs, build paths, missing files and non-zips are refused", () => {
  assert.match(problems("/tmp/template.zip", zip(GOOD)).join(), /file name/);
  assert.match(problems("/tmp/agent-team-template-v1.0.0.zip", zip([...GOOD, ["agent-team-template/agents/__pycache__/x.pyc", "x"]])).join(), /caches/);
  assert.match(problems("/tmp/agent-team-template-v1.0.0.zip", zip([...GOOD, ["agent-team-template/audit/hq-2026-12.jsonl", "x"]])).join(), /never ship/);
  assert.match(problems("/tmp/agent-team-template-v1.0.0.zip", zip([...GOOD, ["agent-team-template/x.md", "see /mnt/project-files/secret"]])).join(), /build path/);
  assert.match(problems("/tmp/agent-team-template-v1.0.0.zip", zip(GOOD.slice(1))).join(), /README\.md is missing/);
  assert.match(problems("/tmp/agent-team-template-v1.0.0.zip", zip([...GOOD, ["../evil", "x"]])).join(), /under agent-team-template/);
  assert.match(problems("/tmp/agent-team-template-v1.0.0.zip", deflateRawSync(Buffer.from("not a zip"))).join(), /not a readable zip/);
  assert.match(problems("/tmp/agent-team-template-v1.0.0.zip", Buffer.alloc(0)).join(), /size/);
});
