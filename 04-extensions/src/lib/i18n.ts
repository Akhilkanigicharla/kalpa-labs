// v0.6 (4 Dec 2026): languages. Most installs are in Romania (Akhil, 4 Dec), so Romanian is the first full translation.
// gettext-style: the English text in the code is the key. Keys may hold placeholders, in order of appearance:
//   {n} a number (re-formatted for the language, and it picks the plural form), {t} text that is itself translated,
//   {s} text kept exactly as it is (names, addresses). The translation refers to them as $1, $2 …
// Anything without a translation simply stays in English, so a missing line can never break a screen.
import { RO } from "./locales/ro";

export type Forms = string | { one: string; few?: string; other: string };
export type Dict = Record<string, Forms>;
export const LANGS: Record<string, { name: string; dict: Dict }> = { ro: { name: "Română", dict: RO } };
export const supported = (l: string | undefined | null): string => { const k = (l ?? "").toLowerCase().split("-")[0] ?? ""; return k in LANGS ? k : "en"; };

type Pat = { re: RegExp; kinds: string[]; out: Forms };
const cache = new Map<string, Pat[]>();
function patterns(lang: string): Pat[] {
  let p = cache.get(lang); if (p) return p;
  p = Object.entries(LANGS[lang]?.dict ?? {}).filter(([k]) => /\{[nts]\}/.test(k)).sort((a, b) => b[0].length - a[0].length).map(([k, out]) => {
    const kinds: string[] = [];
    const src = k.replace(/[.*+?^$()|[\]\\]/g, "\\$&").replace(/\{([nts])\}/g, (_, x: string) => { kinds.push(x); return x === "n" ? "(\\d[\\d,]*)" : "(.+?)"; });
    return { re: new RegExp(`^${src}$`, "s"), kinds, out };
  });
  cache.set(lang, p); return p;
}

/** One piece of text into `lang`. Returns the input when there is no translation. */
export function translate(text: string, lang: string, depth = 0): string {
  if (lang === "en" || !LANGS[lang] || !text || depth > 4) return text;
  const m = /^(\s*)([\s\S]*?)(\s*)$/.exec(text)!; const core = m[2]!; if (!core) return text;
  const wrap = (x: string) => m[1] + x + m[3];
  const dict = LANGS[lang]!.dict; const exact = dict[core];
  if (typeof exact === "string") return wrap(exact);
  for (const p of patterns(lang)) {
    const hit = p.re.exec(core); if (!hit) continue;
    let count: number | null = null;
    const parts = p.kinds.map((kind, i) => {
      const v = hit[i + 1]!;
      if (kind === "n") { const num = Number(v.replace(/,/g, "")); count ??= num; return num.toLocaleString(lang); }
      return kind === "t" ? translate(v, lang, depth + 1) : v;
    });
    const form = typeof p.out === "string" ? p.out : (() => { const r = new Intl.PluralRules(lang).select(count ?? 0); return (r === "one" ? p.out.one : r === "few" ? p.out.few ?? p.out.other : p.out.other); })();
    return wrap(form.replace(/\$(\d)/g, (_, d: string) => parts[Number(d) - 1] ?? ""));
  }
  if (core.includes(" · ")) { const bits = core.split(" · "); const tr = bits.map((b) => translate(b, lang, depth + 1)); if (tr.some((b, i) => b !== bits[i])) return wrap(tr.join(" · ")); }
  return text;
}
