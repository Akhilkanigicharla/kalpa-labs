// v0.6 (4 Dec 2026): languages. Most installs are in Romania (Akhil, 4 Dec), so Romanian is the first full translation.
// gettext-style: the English text in the code is the key. Keys may hold placeholders, in order of appearance:
//   {n} a number (re-formatted for the language, and it picks the plural form), {t} text that is itself translated,
//   {s} text kept exactly as it is (names, addresses). The translation refers to them as $1, $2 …
// Anything without a translation simply stays in English, so a missing line can never break a screen.
import { DE } from "./locales/de";
import { ES } from "./locales/es";
import { FR } from "./locales/fr";
import { HI } from "./locales/hi";
import { ID } from "./locales/id";
import { IT } from "./locales/it";
import { JA } from "./locales/ja";
import { PL } from "./locales/pl";
import { PT } from "./locales/pt";
import { RO } from "./locales/ro";
import { RU } from "./locales/ru";
import { TR } from "./locales/tr";
import { V28_EU } from "./locales/v28-eu";
import { V28_WORLD } from "./locales/v28-world"; import { V29 } from "./locales/v29"; import { V30 } from "./locales/v30"; import { V31 } from "./locales/v31"; import { V32 } from "./locales/v32";

export type Forms = string | { one: string; few?: string; other: string };
export type Dict = Record<string, Forms>;
/** A language written as positions in RO's key list (shorter files, same keys). Pairs like "{n} tab" / "{n} tabs" share one entry. */
export type Listed = Record<number, string | [string, string] | [string, string, string]>;  // v2.7: [one, few, many] for Russian and Polish
const KEYS = Object.keys(RO);
const TWIN: Record<number, number> = { 1: 0, 3: 2, 5: 4, 7: 6, 9: 8, 11: 10, 13: 12, 15: 14, 29: 28, 40: 39, 45: 44, 333: 312 };
export function fromList(l: Listed): Dict {
  const d: Dict = {};
  KEYS.forEach((k, i) => { const v = l[i] ?? l[TWIN[i] ?? -1]; if (v !== undefined) d[k] = typeof v === "string" ? v : v.length === 3 ? { one: v[0], few: v[1], other: v[2] } : { one: v[0], other: v[1] }; });
  return d;
}
export const LANGS: Record<string, { name: string; dict: Dict }> = {
  ro: { name: "Română", dict: { ...RO, ...V28_EU.ro, ...V29.ro, ...V30.ro, ...V31.ro, ...V32.ro } }, es: { name: "Español", dict: { ...fromList(ES), ...V28_EU.es, ...V29.es, ...V30.es, ...V31.es, ...V32.es } }, de: { name: "Deutsch", dict: { ...fromList(DE), ...V28_EU.de, ...V29.de, ...V30.de, ...V31.de, ...V32.de } },
  fr: { name: "Français", dict: { ...fromList(FR), ...V28_EU.fr, ...V29.fr, ...V30.fr, ...V31.fr, ...V32.fr } }, pt: { name: "Português", dict: { ...fromList(PT), ...V28_EU.pt, ...V29.pt, ...V30.pt, ...V31.pt, ...V32.pt } }, hi: { name: "हिन्दी", dict: { ...fromList(HI), ...V28_WORLD.hi, ...V29.hi, ...V30.hi, ...V31.hi, ...V32.hi } },
  // v2.7 (22 Dec 2026, "all our products are world wide"): the next languages by internet users and web content
  // (Internet World Stats via Wikipedia "Languages used on the Internet"; W3Techs content languages, Dec 2025).
  ja: { name: "日本語", dict: { ...fromList(JA), ...V28_WORLD.ja, ...V29.ja, ...V30.ja, ...V31.ja, ...V32.ja } }, ru: { name: "Русский", dict: { ...fromList(RU), ...V28_WORLD.ru, ...V29.ru, ...V30.ru, ...V31.ru, ...V32.ru } }, id: { name: "Bahasa Indonesia", dict: { ...fromList(ID), ...V28_WORLD.id, ...V29.id, ...V30.id, ...V31.id, ...V32.id } },
  it: { name: "Italiano", dict: { ...fromList(IT), ...V28_EU.it, ...V29.it, ...V30.it, ...V31.it, ...V32.it } }, tr: { name: "Türkçe", dict: { ...fromList(TR), ...V28_WORLD.tr, ...V29.tr, ...V30.tr, ...V31.tr, ...V32.tr } }, pl: { name: "Polski", dict: { ...fromList(PL), ...V28_WORLD.pl, ...V29.pl, ...V30.pl, ...V31.pl, ...V32.pl } },
};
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

/** True when `text` has its own entry (even one spelled the same in both languages, like "Feedback"). */
export const known = (text: string, lang: string): boolean => typeof LANGS[lang]?.dict[text.trim()] === "string";

/** One piece of text into `lang`. Returns the input when there is no translation. */
export function translate(text: string, lang: string, depth = 0): string {
  if (lang === "en" || !LANGS[lang] || !text || depth > 4) return text;
  const m = /^(\s*)([\s\S]*?)(\s*)$/.exec(text)!; const core = m[2]!; if (!core) return text;
  const wrap = (x: string) => m[1] + x + m[3];
  const dict = LANGS[lang]!.dict; const exact = dict[core];
  if (typeof exact === "string") return wrap(exact);
  for (const p of patterns(lang)) {
    const hit = p.re.exec(core); if (!hit) continue;
    let count: number | null = null; let loose = false;
    const parts = p.kinds.map((kind, i) => {
      const v = hit[i + 1]!;
      if (kind === "n") { const num = Number(v.replace(/,/g, "")); count ??= num; return num.toLocaleString(lang); }
      if (kind !== "t") return v;
      // a {t} slot only fits text we can translate (or a date/number): "Made in China" must not match "{t} in {t}"
      const out = translate(v, lang, depth + 1); if (out === v && !known(v, lang) && !/\d/.test(v)) loose = true; return out;
    });
    if (loose) continue;
    const form = typeof p.out === "string" ? p.out : (() => { const r = new Intl.PluralRules(lang).select(count ?? 0); return (r === "one" ? p.out.one : r === "few" ? p.out.few ?? p.out.other : p.out.other); })();
    return wrap(form.replace(/\$(\d)/g, (_, d: string) => parts[Number(d) - 1] ?? ""));
  }
  if (core.includes(" · ")) { const bits = core.split(" · "); const tr = bits.map((b) => translate(b, lang, depth + 1)); if (tr.some((b, i) => b !== bits[i])) return wrap(tr.join(" · ")); }
  return text;
}
