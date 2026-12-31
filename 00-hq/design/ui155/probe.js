/* What a customer's phone shows on one page, measured (25 Dec 2026). Returns plain numbers and short examples; ui155.py turns
   them into passes and misses. Runs inside the rendered page. */
() => {
  const vis = (e) => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility === "visible" && s.display !== "none" && +s.opacity > 0.05; };
  const say = (e) => (e.innerText || e.getAttribute("aria-label") || e.value || e.id || e.tagName).trim().replace(/\s+/g, " ").slice(0, 34);
  const all = [...document.body.querySelectorAll("*")].filter((e) => !e.closest("svg") && vis(e));
  const out = { sideways: document.documentElement.scrollWidth - innerWidth, height: document.documentElement.scrollHeight };
  const buttons = all.filter((e) => e.matches("button, [role=button], input[type=submit], a.btn, a[class*=btn], a[class*=cta], summary"));
  out.small = buttons.filter((e) => { const r = e.getBoundingClientRect(); return (r.height < 43.5 || r.width < 43.5) && !e.closest("p,li") && r.right > 0 && r.left < innerWidth; })
    .map((e) => { const r = e.getBoundingClientRect(); return `${say(e)} ${Math.round(r.width)}x${Math.round(r.height)}`; });
  out.wrapped = buttons.filter((e) => { const fs = parseFloat(getComputedStyle(e).fontSize), tops = [], w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT);
    if ((e.innerText || "").trim().includes("\n")) return false;
    for (let n; (n = w.nextNode());) { if (!n.textContent.trim()) continue; const g = document.createRange(); g.selectNodeContents(n); for (const x of g.getClientRects()) if (x.width > 1) tops.push(x.top); }
    tops.sort((a, b) => a - b); return tops.length && tops[tops.length - 1] - tops[0] > fs * 0.8; }).map(say);
  out.zoom = all.filter((e) => e.matches("select,textarea,input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=file]):not([type=range]):not([type=color]):not([type=submit])") && e.tabIndex !== -1 && parseFloat(getComputedStyle(e).fontSize) < 16).map((e) => `${e.id || e.name || say(e)} ${getComputedStyle(e).fontSize}`);
  out.unlabelled = all.filter((e) => e.matches("select,textarea,input:not([type=hidden]):not([type=submit]):not([type=button])") && !e.labels?.length && !e.getAttribute("aria-label") && !e.getAttribute("aria-labelledby") && !e.title).map((e) => e.id || e.name || e.type);
  // corner sizes: round pills and circles count as one style
  const radii = new Map(); for (const e of all) { const s = getComputedStyle(e), r = parseFloat(s.borderTopLeftRadius); if (!r || (s.backgroundColor === "rgba(0, 0, 0, 0)" && s.borderTopWidth === "0px")) continue; const h = e.getBoundingClientRect().height; const k = /%/.test(s.borderTopLeftRadius) || r >= h / 2 - 1 ? "round" : Math.round(r) + "px"; radii.set(k, (radii.get(k) || 0) + 1); }
  out.radii = [...radii].filter(([, n]) => n > 0).sort((a, b) => b[1] - a[1]).map(([k]) => k);
  // colour families in fills, borders and words (30 degree steps, greys left out)
  const hues = new Map(); const cv = document.createElement("canvas"); cv.width = cv.height = 1; const cx = cv.getContext("2d", { willReadFrequently: true });
  const hue = (c) => { if (!c || c === "transparent") return null; cx.clearRect(0, 0, 1, 1); cx.fillStyle = c; cx.fillRect(0, 0, 1, 1); const [r, g, b, a] = cx.getImageData(0, 0, 1, 1).data; if (a < 200) return null; const mx = Math.max(r, g, b), mn = Math.min(r, g, b), d = mx - mn; if (d < 60) return null; let h = mx === r ? ((g - b) / d) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4; h = (h * 60 + 360) % 360; return Math.round(h / 30) % 12; };
  for (const e of all) { if (e.matches("img,canvas,video")) continue; const s = getComputedStyle(e); const own = [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()); for (const c of [s.backgroundColor, own ? s.color : null]) { const h = hue(c); if (h !== null) hues.set(h, (hues.get(h) || 0) + 1); } }
  out.hues = hues.size;
  // left edges used by blocks of text on the first two screens
  const edges = new Map(); for (const e of all) { if (!e.matches("h1,h2,h3,p,button,input,select,img")) continue; const r = e.getBoundingClientRect(); if (r.top > innerHeight * 2 || r.width < 60 || getComputedStyle(e).textAlign === "center") continue; const k = Math.round(r.left / 4) * 4; edges.set(k, (edges.get(k) || 0) + 1); }
  out.edges = edges.size;
  out.nav = !!document.querySelector("nav,[role=navigation],[role=tablist],[role=menubar]") && [...document.querySelectorAll("nav,[role=navigation],[role=tablist],[role=menubar]")].some(vis);
  out.og = !!document.querySelector('meta[property="og:image"]'); out.desc = !!document.querySelector('meta[name="description"]'); out.title = !!document.title.trim();
  out.noindex = /noindex/i.test(document.querySelector('meta[name="robots"]')?.content || "");
  const filled = buttons.filter((e) => { const r = e.getBoundingClientRect(); return r.top < innerHeight && r.bottom > 0 && hue(getComputedStyle(e).backgroundColor) !== null; }); out.filled = filled.map(say);
  const h1 = all.find((e) => e.matches("h1")); out.h1 = h1 ? say(h1) : ""; out.h1Lines = h1 ? Math.round(h1.getBoundingClientRect().height / (parseFloat(getComputedStyle(h1).lineHeight) || 1)) : 0;
  out.words = (document.body.innerText || "").trim().split(/\s+/).length;
  const bg = getComputedStyle(document.body).backgroundColor; cx.clearRect(0, 0, 1, 1); cx.fillStyle = bg === "rgba(0, 0, 0, 0)" ? getComputedStyle(document.documentElement).backgroundColor : bg; cx.fillRect(0, 0, 1, 1); const p = cx.getImageData(0, 0, 1, 1).data; out.page = p[3] ? `${p[0]},${p[1]},${p[2]}` : "255,255,255";
  return out;
}
