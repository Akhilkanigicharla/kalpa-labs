// A tiny D1-compatible database for tests, over Node's built-in SQLite (node:sqlite, Node 22.13+).
// Same calls the Worker uses: prepare(sql).bind(...).first(col?) / .all() / .run(), plus batch() and exec().
// Like D1: foreign keys on, `?1` numbered parameters, booleans and undefined refused (D1 throws on them too).
import { DatabaseSync } from "node:sqlite";
import { readFileSync } from "node:fs";

const SCHEMA = new URL("../schema.sql", import.meta.url);

function check(args) {
  for (const a of args) {
    if (a === undefined) throw new Error("D1_TYPE_ERROR: Type 'undefined' not supported for value 'undefined'");
    if (typeof a === "boolean" || (typeof a === "object" && a !== null)) throw new Error(`D1_TYPE_ERROR: Type '${typeof a}' not supported`);
    if (typeof a === "number" && !Number.isFinite(a)) throw new Error("D1_TYPE_ERROR: non-finite number");
  }
  return args;
}

class Stmt {
  constructor(db, sql, args = []) { this.db = db; this.sql = sql; this.args = args; }
  bind(...args) { return new Stmt(this.db, this.sql, check(args)); }
  #prep() { this.db.queries++; return this.db.raw.prepare(this.sql); }
  async first(col) {
    const row = this.#prep().get(...this.args);
    if (!row) return null;
    return col ? row[col] ?? null : { ...row };
  }
  async all() {
    const results = this.#prep().all(...this.args).map((r) => ({ ...r }));
    return { success: true, results, meta: { changes: 0 } };
  }
  async run() {
    const s = this.#prep();
    if (/\bRETURNING\b/i.test(this.sql)) {
      const results = s.all(...this.args).map((r) => ({ ...r }));
      return { success: true, results, meta: { changes: results.length } };
    }
    const r = s.run(...this.args);
    return { success: true, results: [], meta: { changes: Number(r.changes), last_row_id: Number(r.lastInsertRowid) } };
  }
}

export class D1 {
  constructor() {
    this.raw = new DatabaseSync(":memory:");
    this.raw.exec("PRAGMA foreign_keys = ON;");
    this.raw.exec(readFileSync(SCHEMA, "utf8"));
    this.queries = 0;
    this.fail = null; // set to an Error to make the next query throw (the 500 path)
  }
  prepare(sql) {
    if (this.fail) { const e = this.fail; this.fail = null; throw e; }
    return new Stmt(this, sql);
  }
  // D1 runs a batch as one transaction and counts it as one query.
  async batch(stmts) {
    const q = this.queries;
    this.raw.exec("BEGIN");
    try {
      const out = [];
      for (const s of stmts) out.push(await s.run());
      this.raw.exec("COMMIT");
      this.queries = q + 1;
      return out;
    } catch (e) { this.raw.exec("ROLLBACK"); throw e; }
  }
  async exec(sql) { this.raw.exec(sql); return { count: 1 }; }
  row(sql, ...args) { return this.raw.prepare(sql).get(...args); } // test helper, not part of D1
}
