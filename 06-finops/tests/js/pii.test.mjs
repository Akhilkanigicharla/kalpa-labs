// Ledger Peaks in-browser PII risk scan (app/js/pii.js) against the same synthetic fixtures as the Python scanner
// (tests/test_pii.py): the two must report the same counts, and the browser one must never keep a value.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { parseCsv, parseJson } from "../../app/js/csv.js";
import { find, scanRows, verhoeffOk, luhnOk, gstinOk, ibanOk, ENTITIES } from "../../app/js/pii.js";

const FX = new URL("../fixtures/pii/", import.meta.url);
const read = (f) => readFileSync(new URL(f, FX), "utf8");
const counts = (rep) => Object.fromEntries(Object.entries(rep.hits).map(([k, v]) => [k, v.count]).sort());

// Same numbers as EXPECTED in tests/test_pii.py.
test("llm_logs.csv: same counts as the Python scanner", () => {
  assert.deepEqual(counts(scanRows(parseCsv(read("llm_logs.csv")).rows)),
    { AADHAAR: 1, CARD: 1, EMAIL: 2, GSTIN: 1, IFSC: 1, IN_MOBILE: 3, PAN: 1, UPI_ID: 2 });
});

test("chat_export.jsonl: same counts as the Python scanner", () => {
  assert.deepEqual(counts(scanRows(parseJson(read("chat_export.jsonl")).rows)),
    { AADHAAR: 2, CARD: 1, EMAIL: 1, GSTIN: 1, IFSC: 1, IN_MOBILE: 3, PAN: 1, UPI_ID: 1 });
});

// The Python scanner is India-only; the browser adds IBAN, US SSN and +country phones, so a "+1 415 ..." line in the
// shared negatives file is a real phone shape here. Only the shared (Indian) entities must stay silent.
const WORLD = new Set(["IBAN", "US_SSN", "PHONE_INTL"]);
test("negatives: no false positives on the shared entities", () => {
  const lines = read("negatives.txt").split("\n").filter(Boolean);
  for (const l of lines) assert.deepEqual(find(l).map((h) => h.entity).filter((e) => !WORLD.has(e)), [], l);
});

test("the report keeps counts, columns and row numbers, never a value", () => {
  const rep = scanRows(parseCsv(read("llm_logs.csv")).rows);
  const text = JSON.stringify(rep);
  for (const v of ["7260 1815 9082", "ABCPK1234F", "ravi.kumar@example.in", "4111 1111 1111 1111", "HDFC0001234", "98480"]) {
    assert.ok(!text.includes(v), `value leaked: ${v}`);
  }
  for (const h of Object.values(rep.hits)) assert.ok(h.count > 0 && h.columns && typeof h.columns === "object");
});

test("checksums: Verhoeff, Luhn, GSTIN mod-36, IBAN mod-97", () => {
  assert.equal(verhoeffOk("339099603089"), true);
  assert.equal(verhoeffOk("339099603088"), false);
  assert.equal(luhnOk("4111111111111111"), true);
  assert.equal(luhnOk("4111111111111112"), false);
  assert.equal(gstinOk("36ABCPK1234F1Z6"), true);
  assert.equal(gstinOk("36ABCPK1234F1Z7"), false);
  assert.equal(ibanOk("GB82 WEST 1234 5698 7654 32"), true);
  assert.equal(ibanOk("GB82 WEST 1234 5698 7654 33"), false);
});

test("worldwide recognizers: IBAN, US SSN, international phone; invalid shapes ignored", () => {
  const t = (s) => find(s).map((h) => h.entity);
  assert.deepEqual(t("pay to DE89 3704 0044 0532 0130 00 today"), ["IBAN"]);
  assert.deepEqual(t("ssn 123-45-6789"), ["US_SSN"]);
  assert.deepEqual(t("ssn 666-45-6789"), []);
  assert.deepEqual(t("call +44 20 7946 0958"), ["PHONE_INTL"]);
  assert.ok(ENTITIES.includes("EMAIL") && ENTITIES.includes("AADHAAR"));
});

test("scan caps: very long cells and huge files stop at the cap", () => {
  const rows = Array.from({ length: 50 }, () => ({ a: "x ravi@example.in" }));
  const rep = scanRows(rows, { maxCells: 10 });
  assert.ok(rep.cells <= 10);
  assert.ok(rep.hits.EMAIL.count <= 10);
});
