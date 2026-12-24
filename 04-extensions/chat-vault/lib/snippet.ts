// The line of text under a search result: the one passage of the message that holds the most of the searched words,
// shown once. Markdown marks, code fences and headings are flattened to words, and a phrase repeated back to back (a
// bold title followed by the same heading: "Bake plan Bake plan") is kept once.

/** Markdown to plain words for one line. */
export function flatten(text: string): string {
  return text.replace(/```[^\n]*\n/g, " ").replace(/```/g, " ").replace(/(\*\*|__)(?=\S)|(?<=\S)(\*\*|__)/g, "").replace(/`([^`\n]*)`/g, "$1")
    .replace(/^\s{0,3}(#{1,6}\s+|[-*+]\s+|>\s?)/gm, "").replace(/\s+/g, " ").trim();
}

const norm = (w: string) => w.toLowerCase().replace(/[^\p{L}\p{N}]/gu, "");
/** Drops a run of 1 to 8 words (with at least one real word) that repeats right after itself ("Bake plan Bake plan 1."
 *  -> "Bake plan 1."). */
export function dedupeRuns(s: string): string {
  const w = s.split(" ");
  const wn = w.map(norm);   // normalised once (comparing runs used to re-normalise every word up to 64 times)
  const out: string[] = [], on: string[] = [];
  for (let i = 0; i < w.length;) {
    let skipped = false;
    for (let n = Math.min(8, w.length - i); n >= 1; n--) {
      if (on.length < n) continue;
      let real = false;
      for (let k = 0; k < n && !real; k++) real = wn[i + k]!.length >= 3;
      if (!real) continue;   // "a a a" or "1 2 1 2" are left alone
      let same = true;
      for (let k = 0, o = on.length - n; k < n && same; k++) same = on[o + k] === wn[i + k];
      if (same) { i += n; skipped = true; break; }
    }
    if (!skipped) { out.push(w[i]!); on.push(wn[i]!); i++; }
  }
  return out.join(" ");
}

/** A short piece of the message: the window of about `len` characters with the most different searched words, starting
 *  at a sentence where it can. With no words (a meaning match), the start of the passage. `drop` (the chat's title) is
 *  left out when the message starts with it, since the result card already shows it. */
export function snippet(text: string, terms: string[], len = 180, drop = ""): string {
  let flat = dedupeRuns(flatten(text));
  const d = flatten(drop);
  if (d && flat.toLowerCase().startsWith(d.toLowerCase()) && flat.length > d.length + 20) flat = flat.slice(d.length).replace(/^[\s:.,-]+/, "");
  if (flat.length <= len) return flat;
  const lower = flat.toLowerCase();
  const ts = [...new Set(terms.map((t) => t.toLowerCase()).filter(Boolean))];
  const at = ts.flatMap((t) => { const r: { p: number; t: string }[] = []; let k = lower.indexOf(t); while (k >= 0 && r.length < 50) { r.push({ p: k, t }); k = lower.indexOf(t, k + 1); } return r; }).sort((a, b) => a.p - b.p);
  if (!at.length) return `${flat.slice(0, len - 1).replace(/\s+\S*$/, "")}…`;
  // best window: most different words, then earliest
  let best = at[0]!.p, bestN = 0;
  for (let i = 0, j = 0; i < at.length; i++) {
    const a = at[i]!;
    if (i > 0 && at[i - 1]!.p === a.p) continue;   // the same start gives the same window
    while (j < at.length && at[j]!.p <= a.p + len) j++;   // places start in order, so the window only grows to the right
    const seen = new Set<string>();
    for (let k = i; k < j; k++) { const b = at[k]!; if (b.p + b.t.length <= a.p + len) seen.add(b.t); }
    if (seen.size > bestN) { bestN = seen.size; best = a.p; }
  }
  // start a little before the first word, on a sentence or word start
  let start = Math.max(0, Math.min(best - Math.floor(len / 4), flat.length - len));
  const sentence = flat.lastIndexOf(". ", best);
  if (sentence >= 0 && sentence + 2 >= start - len / 3 && sentence + 2 <= best) start = sentence + 2;
  else if (start > 0) { const sp = flat.indexOf(" ", start); if (sp >= 0 && sp < best) start = sp + 1; }
  const end = Math.min(flat.length, start + len);
  const cut = end < flat.length ? flat.slice(start, end).replace(/\s+\S*$/, "") : flat.slice(start, end);
  return `${start > 0 ? "…" : ""}${cut.trim()}${end < flat.length ? "…" : ""}`;
}
