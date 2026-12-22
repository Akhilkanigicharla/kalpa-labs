// Marks the searched words inside a message that is already on screen (feature 2). Works on text nodes only, so chat text
// is never parsed as HTML. Buttons (such as Copy on code blocks) are skipped.

const esc = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** One pattern for all the words, longest first so "postgresql" wins over "postgres". null when there is nothing to mark. */
export function termPattern(terms: string[]): RegExp | null {
  const list = [...new Set(terms.map((t) => t.trim().toLowerCase()).filter((t) => t.length >= 2))].sort((a, b) => b.length - a.length);
  if (!list.length) return null;
  return new RegExp(`(${list.map(esc).join("|")})`, "giu");
}

/** The search words a person typed, as single words (filters already taken out by parseQuery). */
export const queryWords = (q: string) => q.toLowerCase().split(/[^\p{L}\p{N}_+#.-]+/u).map((w) => w.replace(/^[.-]+|[.-]+$/g, "")).filter((w) => w.length >= 2);

/** Wraps every match under `root` in <mark class="cls">. Returns how many were marked. */
export function markIn(root: Element, terms: string[], cls = "hl"): number {
  const re = termPattern(terms);
  if (!re) return 0;
  const doc = root.ownerDocument;
  const walker = doc.createTreeWalker(root, 4 /* NodeFilter.SHOW_TEXT */);
  const nodes: Text[] = [];
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    const p = (n as Text).parentElement;
    if (!p || p.closest("button, mark, script, style")) continue;
    if ((n as Text).data.trim()) nodes.push(n as Text);
  }
  let count = 0;
  for (const t of nodes) {
    const parts = t.data.split(re);
    if (parts.length < 2) continue;
    const frag = doc.createDocumentFragment();
    parts.forEach((part, k) => {
      if (!part) return;
      if (k % 2) { const m = doc.createElement("mark"); m.className = cls; m.textContent = part; frag.append(m); count++; }
      else frag.append(doc.createTextNode(part));
    });
    t.replaceWith(frag);
  }
  return count;
}

/** Removes marks added by markIn (the text stays exactly as it was). */
export function unmark(root: Element, cls = "hl") {
  for (const m of [...root.querySelectorAll(`mark.${cls}`)]) m.replaceWith(m.ownerDocument.createTextNode(m.textContent ?? ""));
  root.normalize();
}
