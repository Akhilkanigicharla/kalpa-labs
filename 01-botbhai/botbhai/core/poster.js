// Starter tier counter poster (A286, P1 Starter: "WhatsApp chat link + QR poster for the counter").
// One A4 page: business name, a big QR of the wa.me chat link, the call to scan in 5 languages
// (English, Telugu script, Hindi script, Tenglish, Hinglish: CLAUDE.md rule 10), and the link printed for people without a camera app.
// Self-contained HTML (fonts embedded) so Chromium prints the same PDF offline. Pure functions, no npm packages.
const fs = require("fs");
const path = require("path");
const { renderSVG } = require("./vendor/uqr/index.cjs"); // MIT © Project Nayuki, © 2023 Anthony Fu (unmodified)

const FONTS = path.join(__dirname, "..", "..", "..", "00-hq", "design", "fonts"); // Kalpavruksha fonts, SIL OFL
// Claude's drafts; free-agent cross-check rows K214 / K223 (00-hq/tasks/b1.json).
const LINES = [
  ["en", "Scan to book on WhatsApp"],
  ["te", "WhatsApp లో బుక్ చేయడానికి స్కాన్ చేయండి"],
  ["hi", "WhatsApp पर बुक करने के लिए स्कैन करें"],
  ["te-Latn", "WhatsApp lo book cheyyadaniki scan cheyyandi"],
  ["hi-Latn", "WhatsApp par book karne ke liye scan karein"],
];
const PREFILL = "Hi";

const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

// Indian WhatsApp number → digits with country code. 10 digits get 91; anything else that isn't 91 + 10 digits is refused.
function waNumber(phone) {
  const d = String(phone == null ? "" : phone).replace(/[\s()+-]/g, "");
  if (!/^\d+$/.test(d)) throw new Error("phone: digits only");
  const n = d.length === 10 ? "91" + d : d.length === 11 && d[0] === "0" ? "91" + d.slice(1) : d;
  if (!/^91[6-9]\d{9}$/.test(n)) throw new Error("phone: needs an Indian mobile number");
  return n;
}
function chatLink(phone, text = PREFILL) {
  return "https://wa.me/" + waNumber(phone) + (text ? "?text=" + encodeURIComponent(String(text).slice(0, 200)) : "");
}
function cleanName(name) {
  const s = String(name == null ? "" : name).replace(/[\u0000-\u001f\u007f]/g, "").replace(/\s+/g, " ").trim();
  if (!s) throw new Error("business: name needed");
  return s.length > 80 ? s.slice(0, 79) + "…" : s;
}
// Long names shrink instead of running off the page (worst-case data rule).
const nameSize = (s) => (s.length <= 18 ? 64 : s.length <= 30 ? 50 : s.length <= 48 ? 38 : 30);

function fontFace(family, file, weight) {
  const f = path.join(FONTS, file);
  if (!fs.existsSync(f)) return "";
  return `@font-face{font-family:"${family}";font-weight:${weight};src:url(data:font/woff;base64,${fs.readFileSync(f).toString("base64")}) format("woff")}`;
}

function posterHTML({ business, phone, text } = {}) {
  const name = cleanName(business), link = chatLink(phone, text);
  const qr = renderSVG(link, { ecc: "Q", border: 4, pixelSize: 1, whiteColor: "#FFFFFF", blackColor: "#000000" })
    .replace(/^<svg /, '<svg role="img" aria-label="QR code: chat with us on WhatsApp" ');
  const shown = link.replace(/^https:\/\//, "").replace(/\?.*$/, "");
  const fonts = [fontFace("Rozha One", "rozha-one-latin-400-normal.woff", 400), fontFace("Anek Latin", "anek-latin-latin-600-normal.woff", 600),
    fontFace("Anek Latin", "anek-latin-latin-700-normal.woff", 700), fontFace("Anek Telugu", "anek-telugu-telugu-700-normal.woff", 700),
    fontFace("Anek Devanagari", "anek-devanagari-devanagari-700-normal.woff", 700)].join("");
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(name)} · WhatsApp poster</title>
<style>${fonts}
@page{size:A4;margin:0}
*{box-sizing:border-box;margin:0}
html,body{background:#F4EEDC;color:#1E2A1F;-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{font-family:"Anek Latin","Anek Telugu","Anek Devanagari",sans-serif}
.page{width:210mm;height:297mm;overflow:hidden;display:flex;flex-direction:column;align-items:center;text-align:center;padding:16mm 14mm 12mm;border:6mm solid #1D3A25}
.eyebrow{font-weight:700;letter-spacing:.06em;color:#8A4A28;font-size:20px}
h1{font-family:"Rozha One",serif;font-weight:400;line-height:1.1;margin:4mm 0 6mm;overflow-wrap:anywhere;max-width:100%}
.qr{width:112mm;height:112mm;background:#fff;padding:3mm;border-radius:4mm;border:1.2mm solid #1D3A25}
.qr svg{width:100%;height:100%;display:block}
.lines{list-style:none;padding:0;margin:7mm 0 0;display:grid;gap:2.2mm}
.lines li{font-weight:700;font-size:24px;line-height:1.25}
.lines li:first-child{font-size:34px;color:#1D3A25}
.lines li[lang=te]{font-family:"Anek Latin","Anek Telugu",sans-serif}
.lines li[lang=hi]{font-family:"Anek Latin","Anek Devanagari",sans-serif}
.link{margin-top:auto;font-weight:600;font-size:22px;color:#2F6A3A}
.foot{margin-top:2mm;font-size:14px;color:#5A6152}
</style></head><body><main class="page">
<p class="eyebrow">CHAT WITH US</p>
<h1 style="font-size:${nameSize(name)}px">${esc(name)}</h1>
<div class="qr">${qr}</div>
<ul class="lines">${LINES.map(([l, t]) => `<li lang="${l}">${esc(t)}</li>`).join("")}</ul>
<p class="link">${esc(shown)}</p>
<p class="foot">Open your phone camera, point it at the code, tap the WhatsApp link.</p>
</main></body></html>`;
}

module.exports = { posterHTML, chatLink, waNumber, cleanName, nameSize, LINES };

if (require.main === module) {  // node core/poster.js "<business>" "<phone>" [out.html]
  const [business, phone, out] = process.argv.slice(2);
  const html = posterHTML({ business, phone });
  if (out) fs.writeFileSync(out, html); else process.stdout.write(html);
}
