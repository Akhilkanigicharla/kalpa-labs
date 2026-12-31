// CSV and JSON readers for usage exports (runs in the Web Worker; also imported by node tests).
// RFC 4180: quoted fields, doubled quotes, CR/LF/CRLF, a BOM, and comma, semicolon or tab separators (Excel in many
// European locales saves with semicolons). Rows past maxRows are counted, not kept.
export const MAX_ROWS = 2_000_000;

export function sniffSep(text) {
  const line = text.slice(0, 4000).split(/\r?\n/)[0] || "";
  const count = (c) => line.split(c).length - 1;
  const best = [",", ";", "\t"].map((c) => [c, count(c)]).sort((a, b) => b[1] - a[1])[0];
  return best[1] > 0 ? best[0] : ",";
}

export function parseCsv(text, { maxRows = MAX_ROWS, onProgress = null } = {}) {
  const t = text.charCodeAt(0) === 0xfeff ? text.slice(1) : text;
  const sep = sniffSep(t), n = t.length;
  const rows = [];
  let row = [], field = "", i = 0, quoted = false, header = null, dropped = 0, lastTick = 0;
  const endRow = () => {
    row.push(field); field = "";
    if (!header) header = row.map((h) => h.trim());
    else if (row.length > 1 || row[0] !== "") {
      if (rows.length < maxRows) {
        const o = {};
        for (let k = 0; k < header.length; k++) o[header[k]] = row[k] === undefined ? "" : row[k];
        rows.push(o);
      } else dropped++;
    }
    row = [];
  };
  while (i < n) {
    const c = t[i];
    if (quoted) {
      if (c === '"') {
        if (t[i + 1] === '"') { field += '"'; i += 2; continue; }
        quoted = false; i++; continue;
      }
      field += c; i++; continue;
    }
    if (c === '"' && field === "") { quoted = true; i++; continue; }
    if (c === sep) { row.push(field); field = ""; i++; continue; }
    if (c === "\r" || c === "\n") {
      endRow();
      i += c === "\r" && t[i + 1] === "\n" ? 2 : 1;
      if (onProgress && i - lastTick > 500_000) { lastTick = i; onProgress(i / n); }
      continue;
    }
    field += c; i++;
  }
  if (field !== "" || row.length) endRow();
  return { rows, header: header || [], dropped };
}

// JSON exports come as a list, an object holding a list (data, results, items, observations, records), JSON Lines, or
// the usage APIs' buckets ({data:[{start_time, results:[...]}]}), which are flattened with the bucket time on each row.
const LIST_KEYS = ["data", "results", "items", "observations", "records", "rows", "logs"];

export function parseJson(text, { maxRows = MAX_ROWS } = {}) {
  const t = text.charCodeAt(0) === 0xfeff ? text.slice(1) : text;
  const s = t.trimStart();
  let list;
  if (s.startsWith("[") || (s.startsWith("{") && !looksLikeLines(s))) {
    const obj = JSON.parse(s);
    list = Array.isArray(obj) ? obj : findList(obj);
    if (!list) throw new Error("No list of usage rows found in this JSON file.");
  } else {
    list = [];
    for (const line of s.split(/\r?\n/)) {
      if (!line.trim()) continue;
      list.push(JSON.parse(line));
    }
  }
  const rows = flatten(list);
  return { rows: rows.slice(0, maxRows), dropped: Math.max(0, rows.length - maxRows) };
}

function looksLikeLines(s) {
  const nl = s.indexOf("\n");
  if (nl < 0 || !s.slice(nl).trim()) return false;   // one object and a trailing newline is plain JSON
  try { JSON.parse(s.slice(0, nl)); return true; } catch { return false; }
}

function findList(obj) {
  if (!obj || typeof obj !== "object") return null;
  for (const k of LIST_KEYS) if (Array.isArray(obj[k])) return obj[k];
  if (obj.data && typeof obj.data === "object" && !Array.isArray(obj.data)) return [obj.data];   // OpenRouter /generation
  return null;
}

function flatten(list) {
  const out = [];
  for (const r of list) {
    if (r && typeof r === "object" && Array.isArray(r.results) && ("start_time" in r || "starting_at" in r)) {
      const when = r.start_time ?? r.starting_at;
      for (const x of r.results) out.push({ ...x, __bucket_time: when });
    } else out.push(r);
  }
  return out;
}

// Case-insensitive pick of the first non-empty value among aliased names; "a.b" reads nested objects too.
export function pick(row, ...names) {
  if (!row || typeof row !== "object") return undefined;
  let lower = row.__lower;
  if (!lower) {
    lower = {};
    for (const k of Object.keys(row)) lower[k.toLowerCase()] = row[k];
    Object.defineProperty(row, "__lower", { value: lower, enumerable: false });
  }
  for (const name of names) {
    const n = name.toLowerCase();
    let v = lower[n];
    if (v === undefined && n.includes(".")) {
      v = n.split(".").reduce((o, k) => (o && typeof o === "object" ? (o[k] ?? lowerGet(o, k)) : undefined), row);
    }
    if (v !== undefined && v !== null && v !== "") return v;
  }
  return undefined;
}

function lowerGet(o, k) {
  for (const key of Object.keys(o)) if (key.toLowerCase() === k) return o[key];
  return undefined;
}

export function toInt(v) {
  if (v === undefined || v === null || v === "") return 0;
  const n = Number(String(v).replace(/[,_\s]/g, ""));
  if (!Number.isFinite(n) || n < 0) throw new Error(`not a token count: ${String(v).slice(0, 20)}`);
  return Math.round(n);
}

export function toNum(v) {
  if (v === undefined || v === null || v === "") return null;
  const n = Number(String(v).replace(/[,_\s$]/g, ""));
  return Number.isFinite(n) ? n : null;
}

export function toBool(v) {
  return v === true || /^(true|1|yes|batch)$/i.test(String(v ?? "").trim());
}

// ISO date-time (UTC) from ISO text, unix seconds or milliseconds, or "YYYY-MM-DD".
export function toIso(v) {
  if (v === undefined || v === null || v === "") throw new Error("no time");
  if (typeof v === "number" || /^\d{9,13}$/.test(String(v))) {
    const n = Number(v);
    return new Date(n < 1e11 ? n * 1000 : n).toISOString();
  }
  let s = String(v).trim().replace(/ UTC$/, "Z").replace(/^(\d{4}-\d{2}-\d{2}) (\d)/, "$1T$2");
  const us = s.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})/);   // Azure cost exports: MM/DD/YYYY
  if (us) s = `${us[3]}-${us[1].padStart(2, "0")}-${us[2].padStart(2, "0")}`;
  const d = new Date(/^\d{4}-\d{2}-\d{2}$/.test(s) ? `${s}T00:00:00Z` : /[zZ]|[+-]\d\d:?\d\d$/.test(s) ? s : `${s}Z`);
  if (Number.isNaN(d.getTime())) throw new Error(`bad time: ${s.slice(0, 30)}`);
  return d.toISOString();
}

export function maybeJson(v) {
  if (v && typeof v === "object") return v;
  if (typeof v !== "string" || !/^\s*[[{]/.test(v)) return null;
  try { return JSON.parse(v); } catch { return null; }
}
