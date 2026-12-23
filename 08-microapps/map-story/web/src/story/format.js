// Number words for live data and the odometer roll for the `number` element.

const WORDS = {
  intl: { en: [[1e12, "trillion"], [1e9, "billion"], [1e6, "million"]], te: [[1e12, "ట్రిలియన్"], [1e9, "బిలియన్"], [1e6, "మిలియన్"]], hi: [[1e12, "ट्रिलियन"], [1e9, "बिलियन"], [1e6, "मिलियन"]] },
  indian: { en: [[1e7, "crore"], [1e5, "lakh"]], te: [[1e7, "కోట్లు"], [1e5, "లక్షలు"]], hi: [[1e7, "करोड़"], [1e5, "लाख"]] },
};

const group = (n, style) => new Intl.NumberFormat(style === "indian" ? "en-IN" : "en-US", { maximumFractionDigits: n < 100 ? 1 : 0 }).format(n);

// 1428627663 -> "1.43 billion" (intl) or "142.9 crore" (indian); small numbers keep their digits ("72.5").
export function humanNumber(v, { style = "intl", lang = "en", unit = "" } = {}) {
  if (!Number.isFinite(v)) return "";
  const neg = v < 0, a = Math.abs(v);
  let out = group(a, style);
  for (const [k, w] of WORDS[style === "indian" ? "indian" : "intl"][lang] || WORDS.intl.en) {
    if (a >= k) {
      const x = a / k, digits = x >= 1000 ? 0 : x >= 10 ? 1 : 2;
      out = `${Number(x.toFixed(digits)).toLocaleString(style === "indian" ? "en-IN" : "en-US")} ${w}`;
      break;
    }
  }
  if (unit === "%") out += "%";
  else if (unit === "$") out = "$" + out;
  else if (unit === "years") out += lang === "te" ? " ఏళ్లు" : lang === "hi" ? " वर्ष" : " years";
  return (neg ? "−" : "") + out;
}

// The odometer: digits of the final text roll up from zero as p goes 0 -> 1, other characters stay still.
// Returns [{ch}] for still characters and [{roll}] for digits, where roll is a float 0..9.999 (the renderer draws floor(roll)
// and the next digit moving in). Ease is applied by the caller.
export function rollDigits(text, p) {
  const chars = [...String(text)];
  const digitIdx = chars.map((c, i) => (/[0-9]/.test(c) ? i : -1)).filter((i) => i >= 0);
  if (!digitIdx.length) return chars.map((ch) => ({ ch }));
  const n = digitIdx.length;
  const target = Number(digitIdx.map((i) => chars[i]).join(""));
  const cur = target * Math.max(0, Math.min(1, p));
  return chars.map((ch, i) => {
    const k = digitIdx.indexOf(i);
    if (k < 0) return { ch };
    const place = 10 ** (n - 1 - k);
    // continuous digit: whole part shows, fraction slides the next digit in; the last digit settles exactly at p = 1
    const roll = p >= 1 ? Number(ch) : (cur / place) % 10;
    return { roll };
  });
}
