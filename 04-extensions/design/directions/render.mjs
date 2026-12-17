// Two design directions for Tab Lifeboat, drawn as real HTML with the real fonts and icons, for Akhil to pick
// (17 Dec 2026: "Ui is shit … beat in the world class"). Research and every token's source:
// 04-extensions/research/v26-design-benchmark-2026-12-17.md. Nothing here ships; the pick is built into the extension.
//   node render.mjs            -> writes out/*.html
//   node render.mjs --shots    -> also screenshots them with Playwright (CI: tab-lifeboat-shots.yml)
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const NM = path.resolve(here, "../../src/node_modules");
const out = path.join(here, "out"); mkdirSync(out, { recursive: true });
const icon = (n, cls = "i") => readFileSync(path.join(NM, "lucide-static/icons", `${n}.svg`), "utf8")
  .replace(/<!--[\s\S]*?-->/, "").replace(/\s+/g, " ").replace(/class="[^"]*"/, `class="${cls}" aria-hidden="true"`).replace(/ width="24" height="24"/, "").trim();
const font = (fam, file, extra = "") => `@font-face { font-family: "${fam}"; src: url("file://${NM}/${file}") format("woff2"); font-display: block; ${extra} }`;

// ---- tokens (contrast ratios checked in the research note; every text pair is >= 4.5:1, UI borders >= 3:1)
const DIRS = {
  harbor: {
    name: "Harbor", mood: "Calm and precise: a quiet instrument panel where one blue says safe.",
    fonts: [font("Inter", "@fontsource-variable/inter/files/inter-latin-wght-normal.woff2", "font-weight: 100 900;"), font("Geist Mono", "@fontsource/geist-mono/files/geist-mono-latin-500-normal.woff2", "font-weight: 500;")].join("\n"),
    vars: `--f-ui: "Inter", system-ui, sans-serif; --f-display: "Inter", system-ui, sans-serif; --f-mono: "Geist Mono", ui-monospace, monospace;
      --display-w: 650; --display-ls: -0.022em; --title-w: 550; --r-chip: 6px; --r-btn: 8px; --r-row: 8px; --r-card: 12px; --r-dialog: 16px;
      --row-h: 36px; --btn-h: 36px; --pad: 12px; --body: 13px;`,
    light: `--bg:#FAFAF9; --surface:#FFFFFF; --surface-2:#F4F4F2; --divider:#E6E5E1; --border-input:#8F8C85; --text:#1A1A19; --text-2:#5C5B57; --text-3:#6B6964;
      --accent:#3451D1; --accent-hover:#2A43B3; --accent-fg:#FFFFFF; --accent-subtle:#EEF1FD; --accent-subtle-fg:#2A43B3; --success:#1E7A46; --warning:#9A5B00; --danger:#B42318; --gold:#3451D1;
      --shadow-pop: 0 8px 24px rgba(0,0,0,.12); --shadow-card: none; --btn-lift: inset 0 1px 0 rgba(255,255,255,.12);`,
    dark: `--bg:#111113; --surface:#18181B; --surface-2:#1F1F23; --divider:#2A2A2F; --border-input:#74747E; --text:#EDEDEF; --text-2:#A1A1AA; --text-3:#8B8B94;
      --accent:#8EA2FF; --accent-hover:#A3B3FF; --accent-fg:#0F1330; --accent-subtle:#1E2440; --accent-subtle-fg:#B9C5FF; --success:#5BD08A; --warning:#F2B84B; --danger:#FF8A80; --gold:#8EA2FF;
      --shadow-pop: 0 8px 24px rgba(0,0,0,.5); --shadow-card: none; --btn-lift: inset 0 1px 0 rgba(255,255,255,.18);`,
  },
  lantern: {
    name: "Lantern", mood: "Warm and premium: a well-made paper notebook with a plum ribbon.",
    fonts: [font("Fraunces", "@fontsource-variable/fraunces/files/fraunces-latin-full-normal.woff2", "font-weight: 100 900;"), font("Figtree", "@fontsource-variable/figtree/files/figtree-latin-wght-normal.woff2", "font-weight: 300 900;"), font("Geist Mono", "@fontsource/geist-mono/files/geist-mono-latin-500-normal.woff2", "font-weight: 500;")].join("\n"),
    vars: `--f-ui: "Figtree", system-ui, sans-serif; --f-display: "Fraunces", Georgia, serif; --f-mono: "Geist Mono", ui-monospace, monospace;
      --display-w: 560; --display-ls: -0.01em; --title-w: 600; --r-chip: 8px; --r-btn: 10px; --r-row: 10px; --r-card: 14px; --r-dialog: 20px;
      --row-h: 40px; --btn-h: 38px; --pad: 14px; --body: 14px;`,
    light: `--bg:#F6F1E7; --surface:#FFFDF8; --surface-2:#EFE8DA; --divider:#E4DACB; --border-input:#9A8B91; --text:#2A2024; --text-2:#5E5258; --text-3:#6F6268;
      --accent:#7A3F5E; --accent-hover:#683450; --accent-fg:#FFF8F0; --accent-subtle:#F4E6EC; --accent-subtle-fg:#5E2E48; --success:#2E6B47; --warning:#8A6212; --danger:#A8321F; --gold:#B8892B;
      --shadow-pop: 0 12px 32px rgba(42,32,36,.16); --shadow-card: 0 1px 2px rgba(42,32,36,.06); --btn-lift: 0 1px 0 rgba(42,32,36,.08), inset 0 0 0 1px #5E2E48;`,
    dark: `--bg:#1A1417; --surface:#231B1F; --surface-2:#2C2328; --divider:#3A2F35; --border-input:#85747B; --text:#F3EBE4; --text-2:#C2B4B9; --text-3:#A8999F;
      --accent:#E3A6C4; --accent-hover:#ECBBD3; --accent-fg:#2A1020; --accent-subtle:#3A2330; --accent-subtle-fg:#F0C9DB; --success:#7DD3A0; --warning:#E2B95A; --danger:#FF9A85; --gold:#E2B95A;
      --shadow-pop: 0 12px 32px rgba(0,0,0,.5); --shadow-card: 0 1px 2px rgba(0,0,0,.3); --btn-lift: 0 1px 0 rgba(0,0,0,.3);`,
  },
};

// ---- sample data (made up; letter tiles, not real logos)
const SITES = { gh: ["G", "#24292F"], docs: ["D", "#1A73E8"], yt: ["Y", "#E62117"], notion: ["N", "#37352F"], figma: ["F", "#8B5CF6"], so: ["S", "#E8710A"], mdn: ["M", "#15141A"], wiki: ["W", "#5F6368"], mail: ["M", "#C5221F"], book: ["B", "#0B4A9E"], arx: ["a", "#B31B1B"], maps: ["M", "#188038"] };
const tile = (k) => `<span class="fav" style="--c:${SITES[k][1]}">${SITES[k][0]}</span>`;
const stack = (ks) => `<span class="favs">${ks.map(tile).join("")}</span>`;
const GROUPS = { blue: "#1A73E8", green: "#188038", purple: "#A142F4", orange: "#E8710A", pink: "#D01884" };

const css = (d) => `
${d.fonts}
:root { ${d.vars} ${d.light} color-scheme: light; }
:root[data-theme="dark"] { ${d.dark} color-scheme: dark; }
* { box-sizing: border-box; margin: 0; }
html, body { background: var(--bg); color: var(--text); font: 400 var(--body)/1.5 var(--f-ui); -webkit-font-smoothing: antialiased; font-feature-settings: "cv11", "ss01"; }
.i { width: 16px; height: 16px; flex: none; stroke-width: 1.75; }
.i.lg { width: 20px; height: 20px; }
kbd { font: 500 11px/1 var(--f-mono); color: var(--text-2); background: var(--surface-2); border: 1px solid var(--divider); border-bottom-width: 2px; border-radius: 5px; padding: 3px 5px; }
.btn { display: inline-flex; align-items: center; justify-content: center; gap: 8px; height: var(--btn-h); padding: 0 14px; border-radius: var(--r-btn); font: var(--title-w) 14px var(--f-ui); border: 1px solid transparent; cursor: pointer; white-space: nowrap; }
.btn.primary { background: var(--accent); color: var(--accent-fg); box-shadow: var(--btn-lift); }
.btn.secondary { background: var(--surface); color: var(--text); border-color: var(--divider); }
.btn.ghost { background: transparent; color: var(--text-2); }
.btn.danger { background: transparent; color: var(--danger); }
.btn.sm { height: 30px; padding: 0 10px; font-size: 13px; gap: 6px; }
.icon-btn { width: 32px; height: 32px; display: grid; place-items: center; border-radius: var(--r-btn); color: var(--text-2); background: transparent; border: 0; }
.chip { display: inline-flex; align-items: center; gap: 6px; height: 24px; padding: 0 9px; border-radius: var(--r-chip); font: 500 12px var(--f-ui); color: var(--text-2); background: var(--surface-2); }
.chip .dot { width: 6px; height: 6px; border-radius: 50%; background: var(--success); box-shadow: 0 0 0 3px color-mix(in srgb, var(--success) 18%, transparent); }
.fav { width: 16px; height: 16px; border-radius: 4px; display: grid; place-items: center; font: 700 10px/1 var(--f-ui); color: #fff; background: var(--c); flex: none; }
.favs { display: inline-flex; flex: none; }
.favs .fav { box-shadow: 0 0 0 2px var(--surface); }
.favs .fav + .fav { margin-left: -3px; }
.label { font: 600 11px/16px var(--f-ui); letter-spacing: .06em; text-transform: uppercase; color: var(--text-3); }
.meta { font-size: 12px; color: var(--text-3); font-variant-numeric: tabular-nums; }
.gdot { width: 8px; height: 8px; border-radius: 3px; background: var(--g); flex: none; }
.display { font-family: var(--f-display); font-weight: var(--display-w); letter-spacing: var(--display-ls); font-variation-settings: "SOFT" 50, "WONK" 0; }
`;

// ---------- popup
function popup(dir) {
  const L = dir === "lantern";
  const expanded = `
    <div class="tabs">
      <div class="grp"><span class="gdot" style="--g:${GROUPS.blue}"></span><span>Papers</span><span class="meta">8</span></div>
      <div class="tab">${tile("arx")}<span class="t">Attention Is All You Need</span><span class="d">arxiv.org</span></div>
      <div class="tab">${tile("docs")}<span class="t">Chapter 3 draft: methods</span><span class="d">docs.google.com</span></div>
      <div class="grp"><span class="gdot" style="--g:${GROUPS.green}"></span><span>Code</span><span class="meta">5</span></div>
      <div class="tab">${tile("gh")}<span class="t">thesis-analysis: notebooks</span><span class="d">github.com</span></div>
      <div class="more">and 19 more tabs</div>
      <div class="row-actions"><button class="btn primary sm">${icon("rotate-ccw")}Restore 24 tabs</button><button class="btn secondary sm">${icon("app-window")}New window</button><button class="icon-btn" aria-label="More">${icon("ellipsis")}</button></div>
    </div>`;
  const row = (favs, title, meta, time, open = false) => `
    <li class="row${open ? " open" : ""}"><div class="row-main">${favs}<div class="rt"><b>${title}</b><span class="meta">${meta}</span></div><span class="time">${time}</span>${icon(open ? "chevron-down" : "chevron-right", "i chev")}</div>${open ? expanded : ""}</li>`;
  const auto = (title, meta, time) => `<li class="row"><div class="row-main"><span class="auto-ic">${icon("history")}</span><div class="rt"><b>${title}</b><span class="meta">${meta}</span></div><span class="time">${time}</span>${icon("chevron-right", "i chev")}</div></li>`;
  const hero = L ? `<div class="safe"><span class="seal">${icon("shield-check", "i lg")}</span><div><b>Your tabs are safe</b><span class="meta">1,284 tabs in 38 sessions · saved every 5 minutes</span></div></div>` : "";
  return `
<div class="pop">
  <header class="pop-h"><div class="brand"><span class="mark">${icon("life-buoy")}</span><span class="wm">Tab Lifeboat</span></div>
    <span class="chip"><i class="dot"></i>Saved 2 min ago</span><button class="icon-btn" aria-label="Settings">${icon("settings")}</button></header>
  ${L ? '<div class="rule"></div>' : ""}
  <div class="body">
    ${hero}
    <label class="search">${icon("search")}<input placeholder="Search 1,284 saved tabs" /><kbd>/</kbd></label>
    <div class="acts"><button class="btn primary">${icon("archive")}Save all tabs</button><button class="btn secondary">${icon("app-window")}This window</button></div>
    <div class="label">Today</div>
    <ul class="list">
      ${row(stack(["arx", "docs", "gh"]), "Thesis research", "24 tabs · 3 groups", "10:42", true)}
      ${auto("Automatic snapshot", "31 tabs · 4 windows", "10:40")}
      ${row(stack(["book", "maps", "mail"]), "Trip to Goa", "12 tabs", "09:15")}
    </ul>
    <div class="label">Yesterday</div>
    <ul class="list">
      ${row(stack(["yt", "notion", "figma"]), "Before the Chrome update", "58 tabs · 6 groups", "Tue")}
    </ul>
  </div>
  <footer class="bar"><span><kbd>Ctrl K</kbd> Actions</span><span><kbd>↵</kbd> Restore</span><span class="grow"></span><a>All sessions ${icon("chevron-right")}</a></footer>
</div>`;
}
const popupCss = (dir) => `
body { width: 380px; }
.pop { width: 380px; min-height: 600px; display: flex; flex-direction: column; background: var(--bg); overflow: hidden; }
.pop-h { height: 52px; display: flex; align-items: center; gap: 8px; padding: 0 8px 0 var(--pad); }
.brand { display: flex; align-items: center; gap: 8px; flex: 1; }
.mark { width: 26px; height: 26px; border-radius: 7px; display: grid; place-items: center; background: var(--accent); color: var(--accent-fg); }
.mark .i { width: 16px; height: 16px; stroke-width: 2.25; }
.wm { font: ${dir === "lantern" ? "560 19px/1 var(--f-display)" : "650 15px/1 var(--f-ui)"}; letter-spacing: ${dir === "lantern" ? "-0.005em" : "-0.01em"}; font-variation-settings: "SOFT" 50; }
.rule { height: 3px; margin: 0 var(--pad); border-radius: 2px; background: radial-gradient(circle at 3px 1.5px, var(--gold) 1.2px, transparent 1.6px) 0 0/7px 3px; opacity: .9; }
.body { padding: 8px var(--pad) 12px; display: flex; flex-direction: column; gap: 10px; flex: 1; }
.safe { display: flex; gap: 12px; align-items: center; padding: 12px 14px; background: var(--surface); border: 1px solid var(--divider); border-radius: var(--r-card); box-shadow: var(--shadow-card); }
.safe b { display: block; font: 560 17px/1.2 var(--f-display); font-variation-settings: "SOFT" 50; }
.seal { width: 36px; height: 36px; border-radius: 50%; display: grid; place-items: center; background: var(--accent-subtle); color: var(--accent-subtle-fg); flex: none; }
.search { display: flex; align-items: center; gap: 8px; height: 40px; padding: 0 10px; background: var(--surface); border: 1px solid var(--border-input); border-radius: var(--r-btn); color: var(--text-3); }
.search input { flex: 1; border: 0; background: transparent; font: 400 14px var(--f-ui); color: var(--text); outline: 0; }
.search input::placeholder { color: var(--text-3); }
.acts { display: grid; grid-template-columns: 1fr auto; gap: 8px; }
.label { margin-top: 4px; }
.list { list-style: none; padding: 0; display: grid; grid-template-columns: minmax(0, 1fr); gap: ${dir === "lantern" ? "6px" : "2px"}; }
.row { border-radius: var(--r-row); ${dir === "lantern" ? "background: var(--surface); border: 1px solid var(--divider); box-shadow: var(--shadow-card);" : ""} }
.row-main { height: var(--row-h); display: flex; align-items: center; gap: 10px; padding: 0 8px 0 10px; border-radius: var(--r-row); }
.row:not(.open) .row-main:hover { background: var(--surface-2); }
${dir === "harbor" ? ".row.open { background: var(--surface); box-shadow: inset 2px 0 0 var(--accent), 0 0 0 1px var(--divider); }" : ".row.open { box-shadow: var(--shadow-pop); border-color: color-mix(in srgb, var(--accent) 35%, var(--divider)); }"}
.rt { flex: 1; min-width: 0; display: flex; align-items: baseline; gap: 8px; }
.rt b { font-weight: var(--title-w); font-size: 14px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.rt .meta { white-space: nowrap; }
.time { font: 500 12px var(--f-ui); color: var(--text-3); font-variant-numeric: tabular-nums; }
.chev { color: var(--text-3); width: 14px; height: 14px; }
.auto-ic { width: 26px; height: 16px; display: grid; place-items: center; color: var(--text-3); }
.tabs { padding: 2px 10px 10px 12px; display: grid; gap: 2px; }
.grp { display: flex; align-items: center; gap: 8px; height: 26px; font: 600 12px var(--f-ui); color: var(--text-2); margin-top: 2px; }
.grp .meta { margin-left: auto; }
.tab { display: flex; align-items: center; gap: 8px; height: 28px; padding-left: 16px; font-size: 13px; }
.tab .t { flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tab .d { font-size: 12px; color: var(--text-3); }
.more { padding-left: 16px; font-size: 12px; color: var(--text-3); height: 24px; display: flex; align-items: center; }
.row-actions { display: flex; gap: 6px; margin-top: 8px; }
.bar { height: 38px; display: flex; align-items: center; gap: 14px; padding: 0 var(--pad); border-top: 1px solid var(--divider); font-size: 12px; color: var(--text-3); background: var(--surface); }
.bar .grow { flex: 1; } .bar a { display: inline-flex; align-items: center; gap: 2px; color: var(--accent-subtle-fg); font-weight: 600; } .bar a .i { width: 14px; height: 14px; }
.bar span { display: inline-flex; align-items: center; gap: 6px; }
`;

// ---------- full sessions page
function sessions(dir) {
  const L = dir === "lantern";
  const nav = [["archive", "Saved sessions", true], ["history", "Snapshots"], ["trash-2", "Recently deleted"], ["search", "Find a tab"], ["folder-input", "Import"], ["file-down", "Backup file"], ["cloud-upload", "Google Drive"], ["settings", "Settings"]];
  const navHtml = nav.map(([i, t, on]) => `<a class="nav${on ? " on" : ""}">${icon(i)}<span>${t}</span></a>`).join("");
  const r = (favs, t, tabs, groups, when, note = "") => `<div class="srow">${favs}<div class="st"><b>${t}</b>${note ? `<span class="note">${icon("sticky-note")}${note}</span>` : ""}</div><span class="c">${tabs}</span><span class="c">${groups}</span><span class="c w">${when}</span><span class="ra"><button class="btn secondary sm">${icon("rotate-ccw")}Restore</button></span></div>`;
  const list = `
      <div class="label">Today</div>
      <div class="table">
        ${r(stack(["arx", "docs", "gh"]), "Thesis research", "24 tabs", "3 groups", "10:42", "Read chapter 3 notes first")}
        ${r(stack(["book", "maps", "mail"]), "Trip to Goa", "12 tabs", "1 group", "09:15")}
      </div>
      <div class="label">This week</div>
      <div class="table">
        ${r(stack(["yt", "notion", "figma"]), "Before the Chrome update", "58 tabs", "6 groups", "Tue 18:03")}
        ${r(stack(["so", "mdn", "gh"]), "Bug hunt: popup sizes", "17 tabs", "2 groups", "Mon 21:47")}
        ${r(stack(["wiki", "docs", "yt"]), "Weekend reading", "9 tabs", "No groups", "Sun 11:20")}
      </div>`;
  const head = `<div class="ph"><div><h1 class="display">Saved sessions</h1><p class="meta">38 sessions · 1,284 tabs · last automatic snapshot 2 minutes ago</p></div>
      <div class="ph-a"><label class="search">${icon("search")}<input placeholder="Search titles, sites and notes" /><kbd>/</kbd></label><button class="btn primary">${icon("archive")}Save all tabs</button></div></div>`;
  if (L) return `<div class="lp"><header class="top"><div class="brand"><span class="mark">${icon("life-buoy")}</span><span class="wm">Tab Lifeboat</span></div><nav class="tabsnav">${nav.slice(0, 6).map(([i, t, on]) => `<a class="${on ? "on" : ""}">${t}</a>`).join("")}</nav><span class="chip"><i class="dot"></i>Saved 2 min ago</span></header><div class="rule"></div><main class="col">${head}<section class="card">${list}</section></main></div>`;
  return `<div class="hp"><aside class="side"><div class="brand"><span class="mark">${icon("life-buoy")}</span><span class="wm">Tab Lifeboat</span></div>${navHtml}<div class="side-pro"><span class="label">Plan</span><b>Pro trial · 9 days left</b><button class="btn secondary sm">See Pro</button></div></aside><main class="main">${head}${list}</main></div>`;
}
const sessionsCss = (dir) => `
body { width: 1280px; }
.brand { display: flex; align-items: center; gap: 10px; }
.mark { width: 28px; height: 28px; border-radius: 8px; display: grid; place-items: center; background: var(--accent); color: var(--accent-fg); }
.wm { font: ${dir === "lantern" ? "560 21px/1 var(--f-display)" : "650 15px/1 var(--f-ui)"}; font-variation-settings: "SOFT" 50; }
.search { display: flex; align-items: center; gap: 8px; height: 38px; width: 300px; padding: 0 10px; background: var(--surface); border: 1px solid var(--border-input); border-radius: var(--r-btn); color: var(--text-3); }
.search input { flex: 1; border: 0; background: transparent; font: 400 14px var(--f-ui); color: var(--text); outline: 0; } .search input::placeholder { color: var(--text-3); }
.ph { display: flex; align-items: flex-end; justify-content: space-between; gap: 24px; margin-bottom: 20px; }
.ph h1 { font-size: ${dir === "lantern" ? "34px" : "24px"}; line-height: 1.15; } .ph .meta { margin-top: 6px; font-size: 13px; }
.ph-a { display: flex; gap: 8px; }
.label { margin: 18px 0 8px; }
.table { display: grid; }
.srow { display: grid; grid-template-columns: 52px 1fr 90px 90px 110px 110px; align-items: center; gap: 8px; height: ${dir === "lantern" ? "52px" : "44px"}; padding: 0 12px; border-radius: var(--r-row); }
.srow + .srow { box-shadow: 0 -1px 0 var(--divider); }
.table:first-of-type .srow:first-child { background: var(--surface-2); box-shadow: none; }
.srow:first-child + .srow { box-shadow: none; }
.srow:first-child { box-shadow: none; }
.st { display: flex; align-items: baseline; gap: 12px; min-width: 0; } .st b { font-weight: var(--title-w); font-size: 14px; white-space: nowrap; }
.note { display: inline-flex; align-items: center; gap: 5px; font-size: 12px; color: var(--text-3); white-space: nowrap; overflow: hidden; } .note .i { width: 13px; height: 13px; }
.c { font-size: 13px; color: var(--text-2); font-variant-numeric: tabular-nums; } .c.w { color: var(--text-3); }
.ra { text-align: right; }
.hp { display: grid; grid-template-columns: 232px 1fr; min-height: 860px; }
.side { background: var(--surface); border-right: 1px solid var(--divider); padding: 16px 12px; display: flex; flex-direction: column; gap: 2px; }
.side .brand { padding: 4px 8px 16px; }
.nav { display: flex; align-items: center; gap: 10px; height: 34px; padding: 0 10px; border-radius: var(--r-row); color: var(--text-2); font-weight: 500; font-size: 13px; }
.nav.on { background: var(--accent-subtle); color: var(--accent-subtle-fg); font-weight: 600; }
.side-pro { margin-top: auto; padding: 12px; border: 1px solid var(--divider); border-radius: var(--r-card); display: grid; gap: 6px; } .side-pro b { font-size: 13px; font-weight: 600; } .side-pro .btn { justify-self: start; }
.main { padding: 32px 40px; max-width: 1048px; }
.lp { min-height: 860px; }
.top { height: 64px; display: flex; align-items: center; gap: 28px; padding: 0 40px; }
.tabsnav { display: flex; gap: 4px; flex: 1; } .tabsnav a { padding: 8px 12px; border-radius: var(--r-btn); color: var(--text-2); font-weight: 500; font-size: 14px; } .tabsnav a.on { background: var(--surface); color: var(--text); box-shadow: var(--shadow-card), 0 0 0 1px var(--divider); font-weight: 600; }
.rule { height: 3px; margin: 0 40px; background: radial-gradient(circle at 3px 1.5px, var(--gold) 1.2px, transparent 1.6px) 0 0/7px 3px; }
.col { max-width: 960px; margin: 36px auto; }
.card { background: var(--surface); border: 1px solid var(--divider); border-radius: var(--r-card); padding: 8px 20px 20px; box-shadow: var(--shadow-card); }
`;

// ---------- Pro and prices
function pro(dir) {
  const L = dir === "lantern";
  const card = (name, price, per, line, btn, best = false) => `<div class="pc${best ? " best" : ""}">${best ? '<span class="tag">Best value</span>' : ""}<span class="pn">${name}</span><div class="pp"><span class="display amt">${price}</span><span class="per">${per}</span></div><p class="pl">${line}</p><button class="btn ${best ? "primary" : "secondary"}">${btn}</button></div>`;
  const feats = [["history", "90 days of snapshots", "Go back to any day, not just the last 3 copies."], ["cloud-upload", "Google Drive backup", "Every hour, into your own Drive, and opened again to check it restores."], ["lock", "Lock it with a passphrase", "Scrambled on your computer. Not even Google can read it."], ["layers", "12 spaces", "Work, study and home, each with its own tabs. Free has 3."], ["file-down", "A backup file every day", "Saved by itself to Downloads/Tab Lifeboat."], ["refresh-cw", "Tidy up with an undo", "Close duplicates and tabs you haven't opened for a week."]];
  return `<main class="pro">
    <p class="label eyebrow">Tab Lifeboat Pro</p>
    <h1 class="display h">Backups that look after themselves</h1>
    <p class="sub">Saving and restoring stay free forever, with no tab limit. Pro adds history, Google Drive and peace of mind.</p>
    <div class="cards">
      ${card("Weekly", "$1.99", "a week", "Renews every week until you cancel.", "Choose weekly")}
      ${card("Monthly", "$2.99", "a month", "Renews every month until you cancel.", "Choose monthly")}
      ${card("Lifetime", "$12", "once", "Pay once. Yours for good.", "Choose lifetime", true)}
    </div>
    <p class="reassure">${icon("shield-check")}<span>Secure checkout by our payment partner. Prices include taxes. Cancel any time from your receipt email. Full refund if you ask within 14 days.</span></p>
    <div class="feats">${feats.map(([i, t, d]) => `<div class="f"><span class="fi">${icon(i)}</span><div><b>${t}</b><p>${d}</p></div></div>`).join("")}</div>
    <p class="free">If Pro ends, nothing you saved is deleted and restoring from Drive keeps working.</p>
  </main>`;
}
const proCss = (dir) => `
body { width: 1280px; }
.pro { max-width: 960px; margin: 0 auto; padding: 56px 40px 64px; }
.eyebrow { color: var(--accent-subtle-fg); }
.h { font-size: ${dir === "lantern" ? "44px" : "36px"}; line-height: 1.1; margin-top: 8px; max-width: 640px; }
.sub { margin-top: 12px; font-size: 16px; color: var(--text-2); max-width: 620px; line-height: 1.55; }
.cards { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-top: 36px; }
.pc { position: relative; display: flex; flex-direction: column; gap: 6px; padding: 24px; background: var(--surface); border: 1px solid var(--divider); border-radius: var(--r-card); box-shadow: var(--shadow-card); }
.pc.best { border: 2px solid var(--accent); padding: 23px; ${dir === "lantern" ? "background: var(--accent-subtle);" : ""} }
.tag { position: absolute; top: -11px; left: 22px; height: 22px; padding: 0 9px; display: inline-flex; align-items: center; border-radius: var(--r-chip); background: var(--accent); color: var(--accent-fg); font: 600 11px var(--f-ui); letter-spacing: .04em; text-transform: uppercase; }
.pn { font-weight: 600; font-size: 14px; color: var(--text-2); }
.pp { display: flex; align-items: baseline; gap: 8px; margin-top: 4px; } .amt { font-size: 40px; line-height: 1; font-variant-numeric: tabular-nums; } .per { color: var(--text-3); font-size: 14px; }
.pl { font-size: 13px; color: var(--text-2); min-height: 40px; }
.pc .btn { margin-top: 8px; width: 100%; height: 40px; }
.reassure { display: flex; gap: 10px; align-items: flex-start; margin-top: 18px; font-size: 13px; color: var(--text-2); } .reassure .i { color: var(--success); margin-top: 2px; }
.feats { display: grid; grid-template-columns: 1fr 1fr; gap: 20px 40px; margin-top: 44px; padding-top: 32px; border-top: 1px solid var(--divider); }
.f { display: flex; gap: 14px; } .f b { font-size: 15px; font-weight: 600; } .f p { font-size: 13px; color: var(--text-2); margin-top: 2px; }
.fi { width: 36px; height: 36px; border-radius: 10px; display: grid; place-items: center; background: var(--accent-subtle); color: var(--accent-subtle-fg); flex: none; }
.free { margin-top: 32px; font-size: 13px; color: var(--text-3); }
`;

// ---------- payment complete
function thanks(dir) {
  const L = dir === "lantern";
  const items = ["90 days of snapshot history", "Google Drive backup every hour, checked", "Lock backups with your passphrase", "12 spaces and a daily backup file"];
  return `<main class="ty"><div class="tc">
    <span class="tick">${icon(L ? "badge-check" : "check")}</span>
    <h1 class="display">${L ? "Thank you. You're on Pro." : "Payment complete"}</h1>
    <p class="plan">Tab Lifeboat Pro, monthly. It renews on <b>17 Jan 2027</b>, or ends then if you cancel.</p>
    <ul class="un">${items.map((t) => `<li>${icon("circle-check")}<span>${t}</span></li>`).join("")}</ul>
    <div class="first"><span class="fi">${icon("cloud-upload")}</span><div><b>One step makes Pro worth it</b><p>Turn on Google Drive backup, so a lost laptop never means lost tabs.</p></div></div>
    <div class="ta"><button class="btn primary">${icon("cloud-upload")}Turn on Drive backup</button><button class="btn ghost">Back to my sessions</button></div>
    <p class="rc">${icon("receipt")}<span>Your receipt and licence key are in your email from our payment partner. Full refund if you ask within 14 days.</span></p>
  </div></main>`;
}
const thanksCss = (dir) => `
body { width: 1280px; }
.ty { min-height: 860px; display: grid; place-items: center; padding: 48px; ${dir === "lantern" ? "background: radial-gradient(800px 420px at 50% 0%, var(--accent-subtle), transparent 70%), var(--bg);" : ""} }
.tc { width: 560px; background: var(--surface); border: 1px solid var(--divider); border-radius: var(--r-dialog); padding: 40px; box-shadow: var(--shadow-pop); }
.tick { width: 52px; height: 52px; border-radius: 50%; display: grid; place-items: center; background: ${dir === "lantern" ? "var(--accent)" : "var(--success)"}; color: ${dir === "lantern" ? "var(--accent-fg)" : "#fff"}; }
:root[data-theme="dark"] .tick { color: ${dir === "lantern" ? "var(--accent-fg)" : "#0B1F14"}; }
.tick .i { width: 26px; height: 26px; stroke-width: 2.5; }
h1 { margin-top: 20px; font-size: ${dir === "lantern" ? "36px" : "28px"}; line-height: 1.15; }
.plan { margin-top: 10px; font-size: 15px; color: var(--text-2); }
.plan b { color: var(--text); font-weight: 600; }
.un { list-style: none; padding: 0; margin-top: 22px; display: grid; gap: 10px; } .un li { display: flex; gap: 10px; align-items: center; font-size: 14px; } .un .i { color: var(--success); }
.first { display: flex; gap: 14px; margin-top: 24px; padding: 16px; border-radius: var(--r-card); background: var(--accent-subtle); color: var(--accent-subtle-fg); }
.first b { font-weight: 650; font-size: 14px; } .first p { font-size: 13px; margin-top: 2px; color: var(--text-2); }
.fi { width: 36px; height: 36px; border-radius: 10px; display: grid; place-items: center; background: var(--surface); color: var(--accent-subtle-fg); flex: none; }
.ta { display: flex; gap: 8px; margin-top: 20px; } .ta .btn { height: 42px; }
.rc { display: flex; gap: 10px; margin-top: 22px; padding-top: 18px; border-top: 1px solid var(--divider); font-size: 12px; color: var(--text-3); } .rc .i { width: 15px; height: 15px; flex: none; margin-top: 1px; }
`;

const SURF = { popup: [popup, popupCss, 380, 600], sessions: [sessions, sessionsCss, 1280, 860], pro: [pro, proCss, 1280, 1040], thanks: [thanks, thanksCss, 1280, 860] };
const files = [];
for (const [dk, d] of Object.entries(DIRS)) for (const [sk, [body, sc, w, h]] of Object.entries(SURF)) for (const theme of ["light", "dark"]) {
  const f = path.join(out, `${dk}-${sk}-${theme}.html`);
  writeFileSync(f, `<!doctype html><html lang="en" data-theme="${theme}"><head><meta charset="utf-8"><title>${d.name} · ${sk}</title><style>${css(d)}${sc(dk)}</style></head><body>${body(dk)}</body></html>`);
  files.push({ f, w, h, name: `${dk}-${sk}-${theme}`, ui: dk === "harbor" ? "Inter" : "Figtree" });
}
console.log(`wrote ${files.length} pages to ${out}`);

if (process.argv.includes("--shots")) {
  const { chromium } = await import(path.join(NM, "playwright/index.mjs"));
  const shots = path.join(here, "shots"); mkdirSync(shots, { recursive: true });
  const browser = await chromium.launch();
  for (const { f, w, h, name, ui } of files) {
    const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 2 });
    await page.goto(`file://${f}`); await page.evaluate(() => document.fonts.ready);
    const fam = await page.evaluate(() => [...document.fonts].filter((x) => x.status === "loaded").map((x) => x.family));
    if (!fam.includes(ui)) throw new Error(`${name}: the ${ui} font did not load (${fam.join(", ") || "none"})`);
    await page.screenshot({ path: path.join(shots, `${name}.png`), fullPage: true });
    await page.close();
  }
  await browser.close();
  console.log(`saved ${files.length} screenshots to ${shots}`);
}
