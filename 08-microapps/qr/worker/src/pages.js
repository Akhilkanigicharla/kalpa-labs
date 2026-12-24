// The few HTML pages a scanner can see: the "you're going to …" check page, not found, switched off, report form.
// White Kalpa look, system fonts, no scripts. English, Telugu and Hindi from the phone's language.
const T = {
  en: { going: "This code opens", go: "Continue", pay: "Open payment app", call: "Call", mail: "Write email",
    why: "Check the website name before you type a password or pay.", report: "Report this code", nf: "This code doesn't exist",
    nfw: "Check that you scanned the whole code.", off: "This code was switched off", offw: "It was reported for fraud and is being checked. Don't pay or sign in through it.",
    rh: "Report a QR code", rw: "Tell us what is wrong. We check every report.", send: "Send report", thanks: "Thank you. We'll check this code.",
    r1: "Fake or fraud website", r2: "Asks for money it shouldn't", r3: "Wrong or broken link", r4: "Something else", by: "Short links by Kalpa QR" },
  te: { going: "ఈ కోడ్ తెరిచేది", go: "కొనసాగండి", pay: "చెల్లింపు యాప్ తెరవండి", call: "కాల్ చేయండి", mail: "ఈమెయిల్ రాయండి",
    why: "పాస్‌వర్డ్ టైప్ చేసే ముందు లేదా చెల్లించే ముందు వెబ్‌సైట్ పేరు చూడండి.", report: "ఈ కోడ్‌ను రిపోర్ట్ చేయండి", nf: "ఈ కోడ్ లేదు",
    nfw: "కోడ్ మొత్తం స్కాన్ అయిందో చూడండి.", off: "ఈ కోడ్ ఆపివేయబడింది", offw: "మోసం అని రిపోర్ట్ వచ్చింది, పరిశీలిస్తున్నాం. దీని ద్వారా చెల్లించకండి, లాగిన్ అవ్వకండి.",
    rh: "QR కోడ్‌ను రిపోర్ట్ చేయండి", rw: "ఏం తప్పో చెప్పండి. ప్రతి రిపోర్ట్ చూస్తాం.", send: "రిపోర్ట్ పంపండి", thanks: "ధన్యవాదాలు. ఈ కోడ్‌ను పరిశీలిస్తాం.",
    r1: "నకిలీ లేదా మోసం వెబ్‌సైట్", r2: "అడగకూడని డబ్బు అడుగుతోంది", r3: "తప్పు లేదా పనిచేయని లింక్", r4: "ఇంకేదైనా", by: "Kalpa QR షార్ట్ లింక్‌లు" },
  hi: { going: "यह कोड खोलेगा", go: "आगे बढ़ें", pay: "पेमेंट ऐप खोलें", call: "कॉल करें", mail: "ईमेल लिखें",
    why: "पासवर्ड डालने या पैसे देने से पहले वेबसाइट का नाम देखें।", report: "इस कोड की शिकायत करें", nf: "यह कोड मौजूद नहीं है",
    nfw: "देखें कि पूरा कोड स्कैन हुआ है।", off: "यह कोड बंद कर दिया गया है", offw: "इसकी धोखाधड़ी की शिकायत आई है और जाँच चल रही है। इससे भुगतान या लॉगिन न करें।",
    rh: "QR कोड की शिकायत करें", rw: "बताइए क्या गलत है। हम हर शिकायत देखते हैं।", send: "शिकायत भेजें", thanks: "धन्यवाद। हम इस कोड की जाँच करेंगे।",
    r1: "नकली या धोखे वाली वेबसाइट", r2: "ऐसे पैसे माँगता है जो नहीं माँगने चाहिए", r3: "गलत या टूटा लिंक", r4: "कुछ और", by: "Kalpa QR छोटे लिंक" },
};

export const REASONS = ["fraud", "money", "broken", "other"];

export function lang(req) {
  const a = (req.headers.get("Accept-Language") || "").toLowerCase();
  for (const part of a.split(",")) {
    const code = part.trim().slice(0, 2);
    if (T[code]) return code;
  }
  return "en";
}

export const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

function shell(l, title, body) {
  return `<!doctype html><html lang="${l}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>${esc(title)}</title><style>
:root{color-scheme:light dark;--bg:#fff;--fg:#14251b;--mute:#4b5d52;--line:#dfe7e1;--brand:#1f6b45;--warn:#8a4b00}
@media (prefers-color-scheme:dark){:root{--bg:#0f1712;--fg:#e9f1ec;--mute:#a9b8ae;--line:#26352c;--brand:#5fc28c;--warn:#ffb35c}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,-apple-system,"Segoe UI","Noto Sans","Noto Sans Telugu","Noto Sans Devanagari",sans-serif}
main{max-width:30rem;margin:0 auto;padding:2.5rem 1.25rem}h1{font-size:1.35rem;margin:0 0 .5rem}p{color:var(--mute)}
.host{font-size:1.6rem;font-weight:700;word-break:break-all;margin:.25rem 0 1rem;color:var(--fg)}.full{font-size:.85rem;word-break:break-all}
a.btn,button{display:block;width:100%;min-height:48px;padding:.75rem 1rem;border-radius:12px;border:0;background:var(--brand);color:#fff;font:inherit;font-weight:600;text-align:center;text-decoration:none;cursor:pointer}
a.btn:focus-visible,button:focus-visible,a:focus-visible,input:focus-visible{outline:3px solid var(--brand);outline-offset:3px}
.small{display:inline-block;margin-top:1.25rem;color:var(--mute);min-height:44px;padding:.6rem 0}.warn{color:var(--warn)}
label{display:flex;gap:.6rem;align-items:center;min-height:44px}fieldset{border:1px solid var(--line);border-radius:12px;margin:0 0 1rem;padding:.5rem 1rem}
footer{margin-top:2rem;font-size:.8rem;color:var(--mute)}</style></head><body><main>${body}<footer>${esc(T[l].by)}</footer></main></body></html>`;
}

export function checkPage(l, slug, target) {
  const t = T[l];
  const u = new URL(target);
  let host = u.hostname || u.pathname;
  let go = t.go;
  if (u.protocol === "upi:") { go = t.pay; host = (u.searchParams.get("pn") || u.searchParams.get("pa") || "UPI").slice(0, 80); }
  if (u.protocol === "tel:") { go = t.call; host = u.pathname; }
  if (u.protocol === "mailto:") { go = t.mail; host = u.pathname; }
  return shell(l, t.going, `<h1>${esc(t.going)}</h1><div class="host">${esc(host)}</div><p class="full">${esc(target)}</p>
<p class="warn">${esc(t.why)}</p><a class="btn" href="${esc(target)}" rel="noreferrer">${esc(go)}</a>
<a class="small" href="/report?c=${encodeURIComponent(slug)}">${esc(t.report)}</a>`);
}

export const notFoundPage = (l) => shell(l, T[l].nf, `<h1>${esc(T[l].nf)}</h1><p>${esc(T[l].nfw)}</p>`);
export const offPage = (l, slug) => shell(l, T[l].off, `<h1>${esc(T[l].off)}</h1><p class="warn">${esc(T[l].offw)}</p>`);
export const msgPage = (l, msg) => shell(l, msg, `<h1>${esc(msg)}</h1>`);
export const thanksPage = (l) => shell(l, T[l].thanks, `<h1>${esc(T[l].thanks)}</h1>`);

export function reportPage(l, slug) {
  const t = T[l];
  const opts = REASONS.map((r, i) => `<label><input type="radio" name="reason" value="${r}"${i === 0 ? " checked" : ""}> ${esc(t[`r${i + 1}`])}</label>`).join("");
  return shell(l, t.rh, `<h1>${esc(t.rh)}</h1><p>${esc(t.rw)}</p><form method="post" action="/report">
<input type="hidden" name="c" value="${esc(slug)}"><fieldset>${opts}</fieldset><button type="submit">${esc(t.send)}</button></form>`);
}
