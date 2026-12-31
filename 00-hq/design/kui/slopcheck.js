/* Kalpa slop check: our own browser-side port of the 63 rules in Impeccable's anti-pattern list
   (github.com/pbakaus/impeccable, Apache-2.0, crates/live/assets/antipatterns.json; rule ids kept so findings line up).
   The rules are re-implemented here from their published descriptions; no Impeccable code is copied or run.
   Runs inside a rendered page (Playwright page.evaluate). Returns [{rule, kind, el, note}].
   An element (or any ancestor) with data-impeccable-ignore="rule-a rule-b" waives those rules for itself, as Impeccable does. */
(() => {
  const out = [];
  const W = innerWidth, H = innerHeight;
  const SKIP_TAGS = new Set(["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE", "HEAD", "META", "LINK", "TITLE"]);
  const OVERUSED = ["inter", "roboto", "open sans", "lato", "montserrat", "arial", "helvetica", "fraunces", "instrument sans",
    "instrument serif", "geist", "geist sans", "geist mono", "geistsans", "geistmono", "mona sans", "plus jakarta sans", "space grotesk", "recoleta"];
  const BUZZ = /\b(streamline[sd]?|empower(s|ing)?|supercharge[sd]?|world[- ]class|enterprise[- ]grade|next[- ]generation|cutting[- ]edge|game[- ]chang(er|ing)|revolutioni[sz]e[sd]?|seamless(ly)?|unleash(es|ed)?|elevate[sd]?|harness(es)? the power|best[- ]in[- ]class|state[- ]of[- ]the[- ]art|unlock (the )?(full )?potential|take .{1,20} to the next level)\b/i;
  const css = (e) => getComputedStyle(e);
  const ignored = (e, rule) => { for (let n = e; n && n.nodeType === 1; n = n.parentElement) { const v = n.getAttribute("data-impeccable-ignore"); if (v && (v === "all" || v.split(/[\s,]+/).includes(rule))) return true; } return false; };
  const sel = (e) => { if (!e || e.nodeType !== 1) return "?"; let s = e.tagName.toLowerCase(); if (e.id) s += "#" + e.id; else if (e.classList.length) s += "." + [...e.classList].slice(0, 2).join("."); const t = (e.innerText || e.getAttribute("aria-label") || "").trim().replace(/\s+/g, " ").slice(0, 40); return t ? `${s} "${t}"` : s; };
  const add = (rule, kind, e, note) => { if (e && ignored(e, rule)) return; out.push({ rule, kind, el: sel(e), note: note || "" }); };
  const visible = (e) => { if (!e.getClientRects().length) return false; if (e.checkVisibility && !e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) return false; const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  // colours: rgb()/rgba() directly; oklab(), oklch(), color() and the rest through a 1x1 canvas (color-mix() resolves to these)
  const cv = document.createElement("canvas"); cv.width = cv.height = 1; const cx = cv.getContext("2d", { willReadFrequently: true }); const cache = new Map();
  const rgba = (s) => {
    if (!s || s === "transparent") return null;
    const m = /^rgba?\(([^)]+)\)$/.exec(s.trim());
    if (m) { const p = m[1].split(/[\s,/]+/).filter(Boolean).map(Number); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }; }
    if (cache.has(s)) return cache.get(s);
    let out = null;
    if (cx) { cx.clearRect(0, 0, 1, 1); cx.fillStyle = "#000"; cx.fillStyle = s; cx.fillRect(0, 0, 1, 1); const d = cx.getImageData(0, 0, 1, 1).data; out = d[3] ? { r: d[0], g: d[1], b: d[2], a: +(d[3] / 255).toFixed(3) } : null; }
    cache.set(s, out); return out;
  };
  const allColors = (s) => [...(s || "").matchAll(/rgba?\([^)]+\)/g)].map((m) => rgba(m[0]));
  const hsl = (c) => { const r = c.r / 255, g = c.g / 255, b = c.b / 255, mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2, d = mx - mn; let h = 0, s = 0; if (d) { s = d / (1 - Math.abs(2 * l - 1)); h = mx === r ? ((g - b) / d) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4; h *= 60; if (h < 0) h += 360; } return { h, s, l, chroma: d }; };
  const lum = (c) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const chromatic = (c) => c && c.a > 0.15 && hsl(c).chroma > 0.18;
  const blend = (top, under) => ({ r: top.r * top.a + under.r * (1 - top.a), g: top.g * top.a + under.g * (1 - top.a), b: top.b * top.a + under.b * (1 - top.a), a: 1 });
  // the colour behind an element: first opaque background up the tree; null when an image or gradient sits in between
  const bgOf = (e) => { let acc = null; for (let n = e; n && n.nodeType === 1; n = n.parentElement) { const s = css(n); if (s.backgroundImage && s.backgroundImage !== "none" && !/^radial-gradient\(circle at 1px 1px/.test(s.backgroundImage)) return null; const c = rgba(s.backgroundColor); if (c && c.a > 0) { acc = acc ? blend(acc, c) : c; if (c.a >= 0.99) return acc; } } const root = rgba(css(document.documentElement).backgroundColor) || { r: 255, g: 255, b: 255, a: 1 }; return acc ? blend(acc, root.a ? root : { r: 255, g: 255, b: 255, a: 1 }) : (root.a ? root : { r: 255, g: 255, b: 255, a: 1 }); };
  // characters as a reader counts them: one Telugu or Hindi syllable is several code points
  const seg = typeof Intl !== "undefined" && Intl.Segmenter ? new Intl.Segmenter(undefined, { granularity: "grapheme" }) : null;
  const glyphs = (t) => (seg ? [...seg.segment(t)].length : t.length);
  const ownText = (e) => [...e.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join("").trim();
  const all = [...document.body.querySelectorAll("*")].filter((e) => !SKIP_TAGS.has(e.tagName) && !e.closest("svg *"));
  const vis = all.filter(visible);
  const textEls = vis.filter((e) => ownText(e).length > 0);
  const px = (v) => parseFloat(v) || 0;
  const isCardLike = (e) => { const s = css(e); const bw = px(s.borderTopWidth) + px(s.borderBottomWidth); const bg = rgba(s.backgroundColor); const r = e.getBoundingClientRect(); return px(s.borderTopLeftRadius) >= 6 && (bw > 0 || (bg && bg.a > 0.5 && s.boxShadow !== "none")) && r.width >= 120 && r.height >= 60 && !/^(BUTTON|INPUT|SELECT|TEXTAREA|A|SUMMARY|IMG|svg|LABEL)$/.test(e.tagName) && px(s.paddingTop) + px(s.paddingLeft) >= 12; };

  // ---------- slop ----------
  for (const e of vis) {
    const s = css(e), r = e.getBoundingClientRect();
    const sides = ["Top", "Right", "Bottom", "Left"].map((k) => ({ k, w: px(s[`border${k}Width`]), c: rgba(s[`border${k}Color`]), st: s[`border${k}Style`] }));
    const thick = sides.filter((x) => x.w >= 2 && x.st !== "none"), thin = sides.filter((x) => x.w < 1 || x.st === "none");
    const rad = Math.max(px(s.borderTopLeftRadius), px(s.borderTopRightRadius), px(s.borderBottomLeftRadius), px(s.borderBottomRightRadius));
    if (thick.length === 1 && thin.length === 3 && (thick[0].k === "Left" || thick[0].k === "Right") && chromatic(thick[0].c) && r.height >= 24) add("side-tab", "slop", e, `${thick[0].k.toLowerCase()} ${thick[0].w}px`);
    if (thick.length === 4 && sides.every((x) => x.w >= 3) && chromatic(sides[0].c) && rad >= 8 && r.width > 120 && !/^(INPUT|BUTTON|IMG)$/.test(e.tagName)) add("border-accent-on-rounded", "slop", e, `${sides[0].w}px border, ${rad}px radius`);
    if (s.backgroundClip === "text" || s.webkitBackgroundClip === "text") if (/gradient/.test(s.backgroundImage) && ownText(e)) add("gradient-text", "slop", e);
    const bgi = s.backgroundImage || "";
    if (/gradient/.test(bgi) && r.width * r.height > 20000) {
      const cols = allColors(bgi).filter(Boolean);
      if (/linear-gradient|conic/.test(bgi) && cols.some((c) => { const h = hsl(c); return c.a > 0.3 && h.s > 0.35 && h.h >= 255 && h.h <= 300; })) add("ai-color-palette", "slop", e, "violet gradient");
      if (/radial-gradient/.test(bgi) && !/circle at 1px 1px/.test(bgi) && cols.some((c) => chromatic(c)) && cols.some((c) => c.a === 0 || /transparent/.test(bgi))) {
        const dark = (bgOf(e.parentElement || e) || { r: 255, g: 255, b: 255 }); add(lum(dark) < 0.2 ? "radial-halo" : "radial-spotlight-glow", "slop", e);
      }
      if (/repeating-(linear|radial)-gradient/.test(bgi)) add("repeating-stripes-gradient", "slop", e);
      if ((bgi.match(/linear-gradient/g) || []).length >= 2 && /\d+px \d+px/.test(s.backgroundSize) && !/100%/.test(s.backgroundSize) && !/no-repeat/.test(s.backgroundRepeat)) add("codex-grid-background", "slop", e, s.backgroundSize);
    }
    for (const sh of [s.boxShadow, s.textShadow]) {
      if (!sh || sh === "none") continue;
      for (const part of sh.split(/,(?![^(]*\))/)) {
        const c = rgba(part); const nums = (part.replace(/rgba?\([^)]+\)/, "").match(/-?[\d.]+px/g) || []).map(px);
        if (!c || /inset/.test(part)) continue;
        const [ox = 0, oy = 0, blur = 0] = nums;
        if (chromatic(c) && c.a > 0.25 && blur >= 8 && Math.abs(ox) < 1 && Math.abs(oy) < 1) add("dark-glow", "slop", e, "coloured halo");
        else if (chromatic(c) && c.a > 0.25 && blur >= 12 && lum(bgOf(e.parentElement || e) || { r: 255, g: 255, b: 255 }) < 0.15) add("dark-glow", "slop", e, "coloured shadow on dark");
        if (blur === 0 && (Math.abs(ox) >= 4 || Math.abs(oy) >= 4) && c.a > 0.3) add("hard-offset-shadow", "quality", e, `${ox}px ${oy}px`);
      }
    }
    const an = s.animationName;
    if (an && an !== "none" && s.animationIterationCount === "infinite") {
      if (r.width <= 16 && r.height <= 16) add("pulsing-dot", "slop", e, an);
      if (/step/.test(s.animationTimingFunction) && r.width <= 6 && r.height >= 12) add("blinking-cursor", "slop", e);
      if (/marquee|scroll|ticker/i.test(an) && r.width > W * 0.5) add("marquee", "slop", e, an);
    }
    for (const tf of [s.transitionTimingFunction, s.animationTimingFunction]) {
      for (const m of (tf || "").matchAll(/cubic-bezier\(([^)]+)\)/g)) { const p = m[1].split(",").map(Number); if (p[1] > 1.05 || p[3] > 1.05 || p[1] < -0.05 || p[3] < -0.05) { add("bounce-easing", "slop", e, m[0]); break; } }
    }
    if (px(s.letterSpacing) && ownText(e)) { const em = px(s.letterSpacing) / px(s.fontSize); if (em <= -0.05) add("extreme-negative-tracking", "slop", e, `${em.toFixed(3)}em`); }
    const cp = s.clipPath || "";
    if (/path\(/.test(cp) || (/polygon\(/.test(cp) && (cp.match(/,/g) || []).length >= 7)) add("organic-clip-path", "quality", e);
  }
  // overused font: the first face of body text and headings
  const faces = new Set();
  for (const e of [document.body, ...document.querySelectorAll("h1,h2,h3,p,button,.btn")].filter((x) => x && visible(x))) { const f = css(e).fontFamily.split(",")[0].replace(/["']/g, "").trim().toLowerCase(); if (OVERUSED.includes(f) && !faces.has(f)) { faces.add(f); add("overused-font", "slop", e, f); } }
  // flat type hierarchy
  const sizeOf = (q) => { const e = [...document.querySelectorAll(q)].find(visible); return e ? px(css(e).fontSize) : 0; };
  const body = sizeOf("main p, p") || px(css(document.body).fontSize), h1 = sizeOf("h1"), h2 = sizeOf("h2");
  if (h1 && body && h1 / body < 1.25 && (!h2 || h2 / body < 1.25)) add("flat-type-hierarchy", "slop", document.querySelector("h1"), `h1 ${h1}px, body ${body}px`);
  // nested cards
  const cards = vis.filter(isCardLike);
  for (const c of cards) { const inner = cards.find((d) => d !== c && c.contains(d) && d.getBoundingClientRect().width < c.getBoundingClientRect().width - 16); if (inner) { add("nested-cards", "slop", inner, "inside " + sel(c)); } }
  // monotonous spacing: one spacing value doing nearly all the work
  // as Impeccable (html_patterns.rs): values rounded to 4 px; flagged when one value is over 60% AND the page uses 3 values or fewer
  const sp = {}; for (const e of vis) { const s = css(e); for (const k of ["marginTop", "marginBottom", "paddingTop", "paddingBottom", "rowGap"]) { const v = Math.round(px(s[k]) / 4) * 4; if (v >= 4) sp[v] = (sp[v] || 0) + 1; } }
  const spTotal = Object.values(sp).reduce((a, b) => a + b, 0), spTop = Object.entries(sp).sort((a, b) => b[1] - a[1]);
  if (spTotal >= 10 && spTop[0][1] / spTotal > 0.6 && spTop.length <= 3) add("monotonous-spacing", "slop", document.body, `${spTop[0][0]}px is ${Math.round(100 * spTop[0][1] / spTotal)}% of spacing`);
  // shape-assembled illustration: a large inline SVG built from many primitive shapes, not drawn paths
  for (const svg of document.querySelectorAll("svg")) { if (!visible(svg)) continue; const r = svg.getBoundingClientRect(); const prim = svg.querySelectorAll("rect,circle,ellipse,polygon,line").length, paths = svg.querySelectorAll("path").length; if (r.width >= 220 && r.height >= 120 && prim >= 12 && prim > paths * 2) add("shape-assembled-illustration", "slop", svg, `${prim} shapes`); }
  // icon tile above a heading
  for (const hd of document.querySelectorAll("h2,h3,h4")) { if (!visible(hd)) continue; const prev = hd.previousElementSibling; if (!prev || !visible(prev)) continue; const r = prev.getBoundingClientRect(), s = css(prev), bg = rgba(s.backgroundColor); if (r.width >= 28 && r.width <= 72 && Math.abs(r.width - r.height) < 8 && prev.querySelector("svg,img") && ((bg && bg.a > 0.1) || px(s.borderTopWidth) > 0) && px(s.borderTopLeftRadius) >= 4) add("icon-tile-stack", "slop", prev, "above " + sel(hd)); }
  // italic serif display
  for (const hd of document.querySelectorAll("h1")) { const s = css(hd); if (visible(hd) && s.fontStyle === "italic" && /serif/i.test(s.fontFamily) && !/sans/i.test(s.fontFamily.split(",")[0])) add("italic-serif-display", "slop", hd); }
  // kickers / eyebrows: a tiny tracked uppercase or small-caps block straight above a heading
  const kicker = (e) => { if (!e || !visible(e)) return false; const s = css(e), t = (e.innerText || "").trim(); return t.length > 0 && t.length <= 40 && px(s.fontSize) <= 14.5 && (s.textTransform === "uppercase" || s.fontVariantCaps === "small-caps" || (t === t.toUpperCase() && /[A-Z]/.test(t))) && px(s.letterSpacing) / px(s.fontSize) >= 0.04 && !e.querySelector("h1,h2,h3,h4,input,button") && !/^(A|BUTTON|LABEL|TH|TD|LI|SUMMARY)$/.test(e.tagName); };
  for (const hd of document.querySelectorAll("h1,h2,h3")) {
    if (!visible(hd)) continue;
    let prev = hd.previousElementSibling; while (prev && !visible(prev)) prev = prev.previousElementSibling;
    if (!prev && hd.parentElement && hd.parentElement.firstElementChild === hd) { const pp = hd.parentElement.previousElementSibling; if (pp && kicker(pp)) prev = pp; }
    if (prev && kicker(prev)) add(hd.tagName === "H1" ? "hero-eyebrow-chip" : "kicker-above-heading", "slop", prev, "above " + sel(hd));
  }
  // numbered section labels: small index numbers next to 3+ headings
  let numbered = 0; for (const hd of document.querySelectorAll("h2,h3")) { const box = hd.parentElement; if (!box || !visible(hd)) continue; const n = [...box.parentElement ? box.parentElement.children : []].concat([...box.children]).find((x) => x !== hd && /^\s*(0?\d{1,2}|[ivx]{1,4})[.)]?\s*$/i.test((x.innerText || "").trim()) && visible(x) && px(css(x).fontSize) <= 16); if (n) numbered++; }
  if (numbered >= 3) add("numbered-section-labels", "slop", document.body, `${numbered} headings carry an index number`);
  // copy rules
  const bodyText = [...document.querySelectorAll("main p, main li, main h1, main h2, main h3, p, li")].filter(visible).map((e) => e.innerText).join("\n");
  const dashes = (bodyText.match(/—|--/g) || []).length; if (dashes >= 8 && dashes >= bodyText.length / 500 * 0.8) add("em-dash-overuse", "slop", document.body, `${dashes} em-dashes in ${bodyText.length} chars`);
  const bz = bodyText.match(BUZZ); if (bz) add("marketing-buzzword", "slop", document.body, bz[0]);
  if (/\btheat(er|re)\b/i.test(bodyText)) add("theater-slop-phrase", "slop", document.body);
  const aph = (bodyText.match(/(^|\n|\. )([A-Z][^.\n]{0,30})\. (No|Just|Not|Zero|Never) [^.\n]{1,24}\./g) || []).length + (bodyText.match(/\bNot an? [^.\n]{1,25}\. An? [^.\n]{1,25}\./g) || []).length;
  if (aph >= 3) add("aphoristic-cadence", "slop", document.body, `${aph} rebuttal lines`);
  for (const hd of document.querySelectorAll("h1")) { if (!visible(hd)) continue; const words = hd.innerText.trim().split(/\s+/).length, r = hd.getBoundingClientRect(); if (words >= 6 && px(css(hd).fontSize) >= 48 && r.height > H * 0.4) add("oversized-h1", "slop", hd, `${words} words, ${css(hd).fontSize}`); }
  // a row of 3+ cards that all wear a hairline border and a wide soft shadow
  const rows = new Map(); for (const c of cards) { const s = css(c); const bl = (s.boxShadow.match(/(\d+(?:\.\d+)?)px/g) || []).map(px); if (px(s.borderTopWidth) > 0 && px(s.borderTopWidth) <= 1.5 && s.boxShadow !== "none" && Math.max(...bl, 0) >= 16) { const p = c.parentElement; rows.set(p, (rows.get(p) || 0) + 1); } }
  for (const [p, n] of rows) if (n >= 3) add("gpt-thin-border-wide-shadow", "slop", p, `${n} cards`);

  // ---------- quality ----------
  for (const img of document.querySelectorAll("img")) { const src = img.getAttribute("src"); if (!src || /^(#|about:blank|placeholder)/.test(src) || (img.complete && img.naturalWidth === 0 && visible(img))) add("broken-image", "quality", img, src || "no src"); }
  for (const e of vis) { const s = css(e); if (s.backgroundImage.includes("url(") && /gradient/.test(s.backgroundImage)) { const cols = allColors(s.backgroundImage); if (cols.length && cols.every((c) => c.a >= 0.9)) add("buried-raster", "quality", e, "image under an opaque wash"); } }
  for (const img of document.querySelectorAll("img")) if (img.getClientRects().length && px(css(img).opacity) < 0.1) add("buried-raster", "quality", img, "near-invisible image");
  // text hidden at rest
  let hiddenChars = 0, allChars = 0; for (const e of all) { const t = ownText(e).length; if (!t || !e.getClientRects().length) continue; if (e.closest(".sr,.sr-only,.visually-hidden,[hidden],dialog:not([open]),details:not([open])")) continue; allChars += t; const s = css(e); if (s.visibility === "hidden" || (e.checkVisibility && !e.checkVisibility({ opacityProperty: true }))) hiddenChars += t; }
  if (allChars && hiddenChars / allChars > 0.2) add("content-hidden-at-rest", "quality", document.body, `${Math.round(100 * hiddenChars / allChars)}% of text hidden`);
  // text under another layer
  for (const e of textEls.slice(0, 400)) { const r = e.getBoundingClientRect(); if (r.bottom < 0 || r.top > H || r.width < 8) continue; const x = r.left + Math.min(r.width / 2, 20), y = r.top + r.height / 2; if (x < 0 || x > W) continue; const top = document.elementFromPoint(x, y); if (top && top !== e && !e.contains(top) && !top.contains(e) && css(top).pointerEvents !== "none") { const tb = rgba(css(top).backgroundColor); if (tb && tb.a > 0.9 && !top.closest("header,nav,[role=dialog],.netlify-badge") && css(top).position !== "fixed" && css(top).position !== "sticky") add("text-occlusion", "quality", e, "under " + sel(top)); } }
  // headings, size, leading, tracking, caps, measure
  let last = 0; for (const hd of document.querySelectorAll("h1,h2,h3,h4,h5,h6")) { if (!hd.getClientRects().length) continue; const n = +hd.tagName[1]; if (last && n > last + 1) add("skipped-heading", "quality", hd, `h${last} then h${n}`); last = n; }
  const lineCount = (e) => { const lh = px(css(e).lineHeight) || px(css(e).fontSize) * 1.2; return Math.round(e.getBoundingClientRect().height / lh); };
  for (const e of textEls) {
    const s = css(e), fs = px(s.fontSize), t = ownText(e), inter = e.closest("a,button,label,summary,nav,th,td,select,option");
    const lh = s.lineHeight === "normal" ? fs * 1.2 : px(s.lineHeight);
    if (e.closest("svg") || e.closest(".fig")) continue;
    if (fs < 12 && t.length > 20 && !inter && !e.closest("footer, small, .fine, sup, sub, kbd")) add("tiny-text", "quality", e, `${fs}px`);
    if (fs < 11 && inter && !(fs >= 10 && e.closest("footer"))) add("undersized-ui-text", "quality", e, `${fs}px`);
    if (t.length > 40 && lineCount(e) >= 2 && lh / fs < 1.3 && !/^H[1-3]$/.test(e.tagName)) add("tight-leading", "quality", e, `${(lh / fs).toFixed(2)}`);
    if (t.length >= 80 && s.textTransform === "uppercase") add("all-caps-body", "quality", e);
    if (t.length >= 40 && px(s.letterSpacing) / fs > 0.05 && s.textTransform !== "uppercase") add("wide-tracking", "quality", e, `${(px(s.letterSpacing) / fs).toFixed(2)}em`);
    if (s.textAlign === "justify" && e.getBoundingClientRect().width < 480 && s.hyphens !== "auto") add("justified-text", "quality", e);
  }
  // line length: characters per rendered line on paragraphs
  for (const p of vis.filter((e) => /^(P|LI|DD)$/.test(e.tagName))) { const t = p.innerText.trim(); const n = lineCount(p); if (n >= 2) { const per = glyphs(t) / n; if (per > 85) add("line-length", "quality", p, `~${Math.round(per)} chars a line`); } }
  // body text against the viewport edge
  for (const p of vis.filter((e) => e.tagName === "P" && e.innerText.trim().length > 40)) { const r = p.getBoundingClientRect(), lim = W <= 480 ? 12 : 16; if ((r.left < lim - 0.5 || W - r.right < lim - 0.5) && !p.closest("[style*=fixed],dialog")) { const bgAnc = p.closest("[class]"); add("body-text-viewport-edge", "quality", p, `${Math.round(r.left)}px / ${Math.round(W - r.right)}px from the edge`); } }
  // cramped padding: own text inside a visible box with little inset
  // like Impeccable (has_meaningful_direct_text): only boxes whose own text is longer than 4 characters, so icon tiles and counters pass
  for (const e of textEls.filter((x) => ownText(x).length > 4)) { const s = css(e), bg = rgba(s.backgroundColor), r = e.getBoundingClientRect(); const box = (bg && bg.a > 0.3 && hsl(bg).l < 0.995) || px(s.borderTopWidth) >= 1 && px(s.borderLeftWidth) >= 1; if (!box || s.display.startsWith("inline") && !/^(BUTTON|A)$/.test(e.tagName) || r.height < 20) continue; const fs = px(s.fontSize); const ph = Math.min(px(s.paddingLeft), px(s.paddingRight)) + px(s.borderLeftWidth); if (ph < Math.max(6, fs * 0.45) && !/^(INPUT|SELECT|TEXTAREA|TD|TH|KBD|CODE)$/.test(e.tagName) && px(s.borderTopLeftRadius) < 100) add("cramped-padding", "quality", e, `${ph}px inside`); }
  // heading rhythm: space above vs below
  let tight = 0, hn = 0; for (const hd of document.querySelectorAll("h2,h3")) { if (!visible(hd)) continue; const prev = hd.previousElementSibling, next = hd.nextElementSibling; if (!prev || !next || !visible(prev) || !visible(next)) continue; const r = hd.getBoundingClientRect(), above = r.top - prev.getBoundingClientRect().bottom, below = next.getBoundingClientRect().top - r.bottom; if (above < 0 || below < 0) continue; hn++; if (above <= below) tight++; }
  if (hn >= 3 && tight / hn > 0.5) add("heading-rhythm", "quality", document.body, `${tight} of ${hn} headings sit closer to the block above`);
  // stragglers and unbalanced headings (last line holding one word)
  const lastLineWords = (e) => { const tw = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); const words = []; let n; while ((n = tw.nextNode())) { const re = /\S+/g; let m; while ((m = re.exec(n.textContent))) words.push([n, m.index, m.index + m[0].length]); } if (words.length < 4) return null; const top = (w) => { const rg = document.createRange(); rg.setStart(w[0], w[1]); rg.setEnd(w[0], w[2]); const rs = rg.getClientRects(); return rs.length ? rs[rs.length - 1].top : null; }; const a = top(words[words.length - 1]), b = top(words[words.length - 2]); if (a === null || b === null) return null; return Math.abs(a - b) > 2 ? 1 : 2; };
  // as Impeccable (line_breaks.rs): no straggler check on text set to wrap "pretty", or "balance" up to 6 lines;
  // unbalanced-heading only for headings of 2 or 3 lines that do not balance
  const wrapOf = (e) => { const s = css(e); return s.textWrapStyle || s.textWrap || ""; };
  for (const p of vis.filter((e) => e.tagName === "P" && lineCount(e) >= 2).slice(0, 200)) { const w = wrapOf(p), n = lineCount(p); if (/pretty/.test(w) || (/balance/.test(w) && n <= 6)) continue; if (lastLineWords(p) === 1 && !/(white-space: nowrap)/.test(p.getAttribute("style") || "")) add("straggler", "quality", p); }
  for (const hd of vis.filter((e) => /^H[1-4]$/.test(e.tagName) && lineCount(e) >= 2 && lineCount(e) <= 3)) { if (/balance/.test(wrapOf(hd))) continue; if (lastLineWords(hd) === 1) add("unbalanced-heading", "quality", hd); }
  // overflow that does harm
  for (const e of vis) { const r = e.getBoundingClientRect(); if (r.right > W + 1 && !e.closest("[style*=overflow],.scroll,pre,.tabs,[role=tablist],.tablewrap") && css(e).position !== "fixed") { let clip = false; for (let a = e.parentElement; a; a = a.parentElement) { const o = css(a).overflowX; if (o === "auto" || o === "scroll") { clip = true; break; } } if (!clip) { add("text-overflow", "quality", e, `right edge at ${Math.round(r.right)}px`); break; } } }
  for (const e of textEls) { const s = css(e); if ((s.overflow === "hidden" || s.overflowX === "hidden") && s.textOverflow !== "ellipsis" && e.scrollWidth > e.clientWidth + 2 && !e.closest(".sr,.sr-only,.visually-hidden")) add("text-overflow", "quality", e, "clipped"); }
  // gray text on a coloured surface, and contrast
  for (const e of textEls) {
    if (e.closest(".sr,.sr-only,.visually-hidden,[aria-hidden=true],svg,select,option") || ["INPUT", "TEXTAREA"].includes(e.tagName)) continue;
    { const rr = e.getBoundingClientRect(); if (rr.bottom <= 0 || rr.right <= 0 || rr.left >= W) continue; }
    const s = css(e), fg = rgba(s.color); const bg = bgOf(e); if (!fg || !bg) continue; const c = fg.a < 1 ? blend(fg, bg) : fg;
    const fs = px(s.fontSize), bold = +s.fontWeight >= 700, large = fs >= 24 || (bold && fs >= 18.66);
    const cr = ratio(c, bg); if (cr < (large ? 3 : 4.5)) add("low-contrast", "quality", e, `${cr.toFixed(2)}:1`);
    const hf = hsl(c), hb = hsl(bg); if (hf.chroma < 0.06 && hf.l > 0.3 && hf.l < 0.75 && hb.chroma > 0.25 && hb.s > 0.3) add("gray-on-color", "quality", e);
  }
  // the same words three or more times inside one card
  for (const c of cards) { const seen = {}; for (const e of c.querySelectorAll("*")) { const t = ownText(e); if (t.length >= 4 && visible(e)) seen[t] = (seen[t] || 0) + 1; } for (const [t, n] of Object.entries(seen)) if (n >= 3) add("repeated-container-text", "quality", c, `"${t.slice(0, 30)}" x${n}`); }
  // clipping box around a positioned child that sticks out
  for (const e of vis) { const s = css(e); if (!/hidden|clip/.test(s.overflow)) continue; const r = e.getBoundingClientRect(); for (const k of e.querySelectorAll("*")) { const ks = css(k); if (ks.position !== "absolute" || !visible(k)) continue; const kr = k.getBoundingClientRect(); if ((kr.bottom > r.bottom + 4 || kr.right > r.right + 4) && /tooltip|menu|popover|dropdown|hits|tip/i.test(k.className + k.id + (k.getAttribute("role") || ""))) { add("clipped-overflow-container", "quality", e, "cuts " + sel(k)); break; } } }
  // cards flush against a horizontal scroller's edge
  for (const e of vis) { const s = css(e); if (!/(auto|scroll)/.test(s.overflowX) || e.scrollWidth <= e.clientWidth + 2) continue; const f = [...e.children].find(visible); if (!f) continue; const r = e.getBoundingClientRect(), fr = f.getBoundingClientRect(); if (Math.abs(fr.left - r.left) < 1 && px(s.paddingLeft) < 1 && px(css(f).borderTopLeftRadius) > 0 && px(s.paddingRight) > 0) add("edge-flush-cards", "quality", e); }
  // opening section with one column far past the fold
  if (W >= 900) { const first = [...document.querySelectorAll("main > *, main > div > *")].find((e) => visible(e) && e.getBoundingClientRect().height > 200); if (first) { const kids = [...first.children].filter(visible); const side = kids.filter((a) => kids.some((b) => b !== a && Math.abs(a.getBoundingClientRect().top - b.getBoundingClientRect().top) < 40 && a.getBoundingClientRect().left !== b.getBoundingClientRect().left)); if (side.length >= 2) { const hs = side.map((k) => k.getBoundingClientRect().height); if (Math.max(...hs) > H * 1.5 && Math.min(...hs) < H * 0.9) add("first-viewport-column-overflow", "quality", first, hs.map(Math.round).join(" / ")); } } }
  return out;
})();
