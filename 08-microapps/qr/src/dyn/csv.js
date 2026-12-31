/* Reads a bulk-upload CSV (link, name) the way spreadsheets save it: optional header row, quotes, commas inside
   quotes, CRLF, a UTF-8 byte-order mark, semicolons (Excel in some countries). Never evaluates anything. */
(function (root) {
  "use strict";
  function rows(text) {
    var s = String(text).replace(/^\uFEFF/, "");
    var first = s.split(/\r?\n/, 1)[0] || "";
    var sep = (first.match(/;/g) || []).length > (first.match(/,/g) || []).length ? ";" : ",";
    var out = [], row = [], cell = "", q = false;
    for (var i = 0; i < s.length; i++) {
      var ch = s[i];
      if (q) {
        if (ch === '"' && s[i + 1] === '"') { cell += '"'; i++; } else if (ch === '"') q = false; else cell += ch;
      } else if (ch === '"' && cell === "") q = true;
      else if (ch === sep) { row.push(cell); cell = ""; }
      else if (ch === "\n" || ch === "\r") {
        if (ch === "\r" && s[i + 1] === "\n") i++;
        row.push(cell); out.push(row); row = []; cell = "";
      } else cell += ch;
    }
    if (cell !== "" || row.length) { row.push(cell); out.push(row); }
    return out;
  }

  // -> {rows:[{target,label}], skipped:n}; a first row whose first cell isn't link-like is taken as a header.
  function parse(text, max) {
    var all = rows(text).map(function (r) { return r.map(function (c) { return c.trim(); }); })
      .filter(function (r) { return r.some(function (c) { return c !== ""; }); });
    if (all.length && /^(link|url|target|website|లింక్|लिंक)$/i.test(all[0][0])) all.shift();
    var good = [], skipped = 0;
    all.forEach(function (r) { if (r[0]) good.push({ target: r[0].slice(0, 2048), label: (r[1] || "").slice(0, 200) }); else skipped++; });
    return { rows: good.slice(0, max || 500), skipped: skipped, over: Math.max(0, good.length - (max || 500)) };
  }

  var api = { parse: parse, rows: rows };
  if (typeof module === "object" && module.exports) module.exports = api; else root.KQCsv = api;
})(this);
