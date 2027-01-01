#!/usr/bin/env python3
"""The checks check themselves: the list is whole, planted faults are found, clean code stays clean, and only new faults stop a change.
Run: python3 00-hq/quality/code155/test_code155.py   (needs tools/ installed and ruff)"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import code155
import reader
from facts import Facts

HERE = Path(__file__).resolve().parent
PRODUCT = {"id": "demo", "name": "Demo", "src": ["web"], "server": ["api"], "tests": ["test"], "conf": [], "pkg": [], "home": "web", "key": ["web/pay.js"],
           "traits": ["server", "ui", "input", "act", "saves", "pay", "calls", "form"]}
BAD = {
    "web/index.html": '<!doctype html><html><head></head><body><button><svg></svg></button><p>coming soon</p></body></html>',
    "web/app.js": '''const KEY = "%s";
export async function load(q) { try { const r = await fetch("https://api.kalpa.test/x?q=" + q); return await r.json(); } catch (e) {} }
export function show(name) { document.body.innerHTML = "<b>" + location.hash + "</b>"; }
export const day = () => new Date().toISOString().slice(0, 10);
''' % ("sk-" + "a1B2" * 10),
    "api/hello.mjs": "export default async (req) => { const body = await req.json(); return Response.json({ ...body, plan: 'free' }); };\n",
}
GOOD = {
    "web/index.html": '<!doctype html><html lang="en"><head><meta name="viewport" content="width=device-width"><title>Demo</title></head><body><button>Save</button></body></html>',
    "web/app.js": "export const add = (a, b) => a + b;\n",
    "api/hello.mjs": "export default () => new Response('hello');\n",
}


def checkout(files):
    root = Path(tempfile.mkdtemp())
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    return root


class TheList(unittest.TestCase):
    rules = code155.RULES["rules"]

    def test_155_in_three_groups(self):
        self.assertEqual([r["n"] for r in self.rules], list(range(1, 156)))
        self.assertEqual([sum(r["group"] == g for r in self.rules) for g in code155.GROUPS], [50, 65, 40])

    def test_every_point_he_sent_is_inside_one_check(self):
        rows = json.loads((HERE / "his_lists.json").read_text(encoding="utf-8"))
        rows = rows["rows"] if isinstance(rows, dict) else rows
        ids = {r["id"] for r in rows}
        used = {i for r in self.rules for i in r["his"]}
        self.assertEqual(ids - used, set())
        self.assertEqual(used - ids, set())

    def test_every_check_can_be_answered(self):
        for r in self.rules:
            if r["check"] == "test" and r["n"] != 49:  # 49 looks at the readers' answers
                self.assertIn(r["n"], code155.CHECKS, r["title"])
            if r["check"] == "company":
                self.assertIn(code155.COMPANY["answers"][str(r["n"])]["a"], ("pass", "miss", "look"))

    def test_the_page_people_read_is_up_to_date(self):
        self.assertEqual((HERE.parent / "CODE-155.md").read_text(encoding="utf-8"), code155.markdown())


class TheChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bad = code155.judge(Facts(PRODUCT, checkout(BAD)), {})
        cls.good = code155.judge(Facts(PRODUCT, checkout(GOOD)), {})

    def test_planted_faults_are_found(self):
        for n, what in ((1, "key in the page"), (7, "body copied whole"), (23, "coming soon"), (24, "silent catch"), (25, "no time limit"), (26, "reply not checked"), (31, "day in another country"), (114, "button without a name")):
            self.assertEqual(self.bad[str(n)][0], "miss", what)

        self.assertEqual(self.bad["14"][0], "look", "the address bar is written into the page: a reader decides")

    def test_clean_code_stays_clean(self):
        for n in (1, 7, 14, 23, 24, 25, 26, 31, 38, 114):
            self.assertEqual(self.good[str(n)][0], "pass", (n, self.good[str(n)]))

    def test_unread_is_never_a_pass(self):
        self.assertEqual(self.good["116"][0], "look")

    def test_only_new_faults_stop_a_change(self):
        self.assertEqual(code155.new_faults(self.bad, self.bad), [])
        moved = {k: [a[0], a[1], [[h[0], h[1] + 7, h[2]] for h in a[2]]] for k, a in self.bad.items()}
        self.assertEqual(code155.new_faults(moved, self.bad), [])
        self.assertIn(24, [r["n"] for r, _ in code155.new_faults(self.bad, self.good)])

    def test_taking_a_price_out_of_one_file_is_not_a_new_fault(self):
        five = {f"web/p{i}.js": 'export const price = "₹199";\n' for i in range(5)}
        def look(files): return {"129": code155.judge(Facts(PRODUCT, checkout({**GOOD, **files})), {})["129"]}
        before = look(five)
        self.assertEqual(before["129"][0], "miss")
        self.assertEqual(code155.new_faults(look({**five, "web/p0.js": "export const price = null;\n"}), before), [])
        self.assertEqual(len(code155.new_faults(look({**five, "web/p5.js": five["web/p0.js"]}), before)), 1)


class TheReader(unittest.TestCase):
    x = Facts(PRODUCT, checkout(GOOD))

    def test_an_answer_needs_its_line(self):
        real = {"n": 116, "a": "pass", "file": "web/app.js", "line": 9, "quote": "1| export const add = (a, b) => a + b;"}
        self.assertEqual(reader.proven(self.x, real, {116})["line"], 1)
        self.assertIsNone(reader.proven(self.x, {**real, "quote": "export const sum = 1"}, {116}))
        self.assertIsNone(reader.proven(self.x, {**real, "n": 117}, {116}))

    def test_a_proven_miss_outweighs_a_pass(self):
        rows = [{"n": 5, "a": a, "by": "m", "file": "f", "line": 1, "why": a} for a in ("pass", "miss")]
        self.assertEqual(reader.settle(rows)["5"]["a"], "miss")


if __name__ == "__main__":
    unittest.main()
