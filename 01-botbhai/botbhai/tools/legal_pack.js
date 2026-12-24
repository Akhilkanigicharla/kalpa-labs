// BotBhai policy pack (A135): Terms, DPA, customer privacy notice, acceptable use, support, refund, data retention,
// incident response, as web pages in web/legal/ (linked from the owner app). Every fact comes from a file we already
// keep, so the pages can't drift from them: the signed agreement (tools/sales_kit.js agreementSections), prices.json,
// the customer privacy notice (sales_kit privacy), the DPDP duty map (docs/legal/dpdp-2027.md), the breach runbook
// (docs/legal/breach-runbook.md) and the housekeeping SQL (supabase/schema.sql). Drafts until the lawyer/CA read (C23).
//   node tools/legal_pack.js            writes web/legal/*.html
//   node tools/legal_pack.js --check    exits 1 if web/legal/ is out of date (used by the test)
const fs = require("fs");
const path = require("path");
const K = require("./sales_kit.js");

const OUT = path.join(__dirname, "..", "web", "legal");
const { esc, inr, P, KALPA, VERSION, SUBPROCESSORS } = K;
const SEC = Object.fromEntries(K.agreementSections().map(([id, t, h]) => [id, { t, h }]));
const PACK_VERSION = "Draft v0.1 · 9 Dec 2026";
const DRAFT = "Draft. A lawyer or CA reads it before the first salon signs (C23). The signed agreement wins if the two ever differ.";

// Shared web shell: Kalpa tokens (copied from 00-hq/design/tokens.css, like the other owner-app pages), light + dark.
const CSS = `:root{--bg:#F2EEE3;--panel:#FCFAF4;--fg:#1E2A1F;--muted:#5A6152;--rule:#DCD5C3;--soft:#E9E3D3;--accent:#2F6A3A;--accent-fg:#fff;--gold:#8A6410;--l1:#8A4A28}
@media (prefers-color-scheme:dark) and (max-width:0px){:root:not([data-theme="light"]){--bg:#141A15;--panel:#1C241D;--fg:#EEE8D8;--muted:#A9AE9E;--rule:#2E3A2F;--soft:#243025;--accent:#7DB462;--accent-fg:#10170F;--gold:#D9A93A;--l1:#D08A62}}
:root[data-theme="dark"]{--bg:#141A15;--panel:#1C241D;--fg:#EEE8D8;--muted:#A9AE9E;--rule:#2E3A2F;--soft:#243025;--accent:#7DB462;--accent-fg:#10170F;--gold:#D9A93A;--l1:#D08A62}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.55 "Anek Latin","Anek Telugu",system-ui,sans-serif;overflow-wrap:anywhere}
main{max-width:720px;margin:0 auto;padding:0 20px 48px}
.top{display:flex;justify-content:space-between;align-items:center;gap:12px;min-height:60px;margin:0 -20px;padding:8px 20px;border-bottom:1px solid var(--rule)}
.brand{display:inline-flex;align-items:center;gap:8px;min-height:44px;color:var(--fg);text-decoration:none;font:400 20px/1 "Rozha One",Georgia,serif}
.brand svg{width:28px;height:28px;flex:none}.mk-bg{fill:#1D3A25;stroke:color-mix(in srgb,var(--gold) 45%,transparent);stroke-width:1}.mk-fg{fill:none;stroke:#E8B64A;stroke-width:1.75;stroke-linejoin:round}
.back{display:inline-flex;align-items:center;gap:4px;min-height:44px;font-size:15px;font-weight:600;text-decoration:none}
.back svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.75;stroke-linecap:round;stroke-linejoin:round}
h1{font:400 clamp(36px,8vw,44px)/1.15 "Rozha One",Georgia,serif;margin:32px 0 16px}
h2{font-size:20px;line-height:1.3;color:var(--fg);margin:1.6em 0 .4em}
p,li{margin:0 0 .6em}ol,ul{padding-left:1.3em}
a{color:var(--accent);text-underline-offset:3px}
@media (hover:hover){.back:hover,.list a:hover b{text-decoration:underline;text-underline-offset:3px}}
a:focus-visible{outline:3px solid var(--gold);outline-offset:2px}
.note{background:var(--soft);border:1px solid var(--rule);border-radius:12px;padding:12px 16px;font-size:15px;color:var(--fg)}
.te-sum{font-size:17px;margin:16px 0 24px}
.te{font-family:"Anek Telugu","Anek Latin",system-ui,sans-serif;letter-spacing:0}
.box{background:var(--panel);border:1px solid var(--rule);border-radius:14px;padding:14px 16px;margin:14px 0}
.tw{overflow-x:auto;-webkit-overflow-scrolling:touch}table{border-collapse:collapse;width:100%;font-size:15px}
th,td{text-align:left;padding:8px 6px;border-bottom:1px solid var(--rule);vertical-align:top}th{font-size:13px;color:var(--muted)}
.fill{display:inline-block;min-width:6em;border-bottom:1px solid var(--fg)}
.list{list-style:none;padding:0;margin:0;background:var(--panel);border:1px solid var(--rule);border-radius:18px;overflow:hidden}.list li{margin:0}.list li+li{border-top:1px solid var(--rule)}
.list a{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:2px 16px;min-height:64px;padding:14px 20px;color:var(--fg);text-decoration:none}
.list a b{grid-column:1;font-size:17px;font-weight:600;line-height:1.3}.list span{grid-column:1;color:var(--muted);font-size:15px;line-height:1.45}
.list a::after{content:"";grid-column:2;grid-row:1/span 2;width:8px;height:8px;margin-right:4px;border:solid var(--muted);border-width:2px 2px 0 0;transform:rotate(45deg)}
.list a:focus-visible{outline-offset:-3px}
footer{color:var(--muted);font-size:14px;margin-top:32px;border-top:1px solid var(--rule);padding-top:12px}`;

const CHEV = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg>`;
const page = (slug, title, te, body) => `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<meta name="color-scheme" content="light dark">
<title>${esc(title)} · BotBhai</title>
<meta name="description" content="${esc(title)}: BotBhai by ${KALPA.name}, in plain English.">
<link rel="stylesheet" href="/fonts/fonts.css">
<link rel="stylesheet" href="/tap.css">
<style>${CSS}</style>
<script src="/tap.js" defer></script>
</head>
<body>
<main id="main">
<header class="top"><a class="brand" href="/"><svg viewBox="0 0 28 28" aria-hidden="true"><rect class="mk-bg" x="1" y="1" width="26" height="26" rx="8"/><path class="mk-fg" d="M8 9.5h12v7.5h-6.5L10 20v-3H8z"/></svg>BotBhai</a>${slug === "index" ? `<a class="back" href="/dashboard.html">${CHEV}Back to the app</a>` : `<a class="back" href="./">${CHEV}All policies</a>`}</header>
<h1>${esc(title)}</h1>
<p class="note">${DRAFT}</p>
<p class="te te-sum" lang="te">${te}</p>
${body}
<footer><p>${KALPA.name} · ${KALPA.city} · Udyam ${KALPA.udyam} · ${PACK_VERSION} · agreement ${esc(VERSION)}</p></footer>
</main>
</body>
</html>
`;

const tiersTable = () => `<div class="tw"><table><thead><tr><th>Plan</th><th>Setup</th><th>Monthly</th></tr></thead><tbody>${P.tiers.map((t) =>
  `<tr><td>${esc(t.name)}</td><td>${inr(t.setup)}</td><td>${t.one_time ? "none (one-time)" : inr(t.monthly) + (t.monthly_after ? `, then ${inr(t.monthly_after)}` : "")}</td></tr>`).join("")}</tbody></table></div>`;
const subTable = () => `<div class="tw"><table><thead><tr><th>Sub-processor</th><th>What for</th><th>Note</th></tr></thead><tbody>${SUBPROCESSORS.map((r) =>
  `<tr><td>${esc(r[0])}</td><td>${esc(r[1])}</td><td>${esc(r[2])}</td></tr>`).join("")}</tbody></table></div>`;
const sec = (...ids) => ids.map((id) => `<h2>${SEC[id].t}</h2>\n${SEC[id].h.replace(/<table>/g, '<div class="tw"><table>').replace(/<\/table>/g, "</table></div>")}`).join("\n");

// The customer notice body (English + Telugu) is the same text the salon prints, from sales_kit privacy().
const notice = K.privacy({}).match(/<div class="cols">([\s\S]*)<\/div><\/section>/)[1];

const PAGES = [
  ["terms", "Terms of service", "Short summary of the service agreement every salon signs.",
    "సేవా నిబంధనలు: ప్రతి సెలూన్ సంతకం చేసే ఒప్పందం ఇదే. లాక్-ఇన్ లేదు; ఒక్క WhatsApp తో ఆపేయవచ్చు.",
    `<p>These are the terms in the agreement each salon signs with ${KALPA.name}. Your customers' data is covered separately in the <a href="dpa.html">data processing terms</a>.</p>
${sec("who", "service", "fees", "golive", "stopping", "yourpart", "confidentiality", "limits", "law")}
<h2>Plans and prices</h2>${tiersTable()}
<p>Also read: <a href="acceptable-use.html">acceptable use</a>, <a href="refund.html">refunds</a>, <a href="support.html">support</a>.</p>`],

  ["dpa", "Data processing terms (DPA)", "How Kalpa handles your customers' data for you, under the DPDP Act 2023.",
    "డేటా ప్రాసెసింగ్ నిబంధనలు: మీ కస్టమర్ల డేటాకు మీరే బాధ్యులు (Data Fiduciary); మేము మీ తరఫున మాత్రమే వాడతాం (Data Processor). ఎప్పుడూ అమ్మం.",
    `${sec("data")}
<h2>Sub-processors, in full</h2>${subTable()}
<p>We tell you 10 business days before adding a sub-processor, so you can object or stop. Breach steps: <a href="incident-response.html">incident response</a>. How long each kind of data stays: <a href="data-retention.html">data retention</a>.</p>
<p class="note">Structure and some wording adapted from the Common Paper Cloud Service Agreement v2.1 and Data Processing Agreement v1.1 (commonpaper.com/standards), licensed CC BY 4.0. Changes: shortened, rewritten in plain English for India and the DPDP Act 2023.</p>`],

  ["privacy", "Customer privacy notice", "The notice your customers see: what the salon collects, why, and their rights.",
    "కస్టమర్ గోప్యతా నోటీసు: సెలూన్ ఏ వివరాలు తీసుకుంటుంది, ఎందుకు, STOP తో ఎలా ఆపాలి. కింద తెలుగులో పూర్తిగా ఉంది.",
    `<p>Each salon gets this notice with its own name and phone filled in, printed for the counter and sent as a link. Below is the template.</p>
<div class="box">${notice}</div>
<h2>What Kalpa keeps about you, the salon owner</h2>
<ul><li>Your salon's name, the owner's WhatsApp number (for booking alerts) and your settings: prices, hours, address.</li>
<li>Your app sign-in (via our database provider) and, if you turn on alerts, your phone's push address and language.</li>
<li>Our invoices to you and the receipts you send.</li></ul>
<p>We use these only to run your service and bill you. Questions: the WhatsApp number on your invoice; we reply within 7 days.</p>`],

  ["acceptable-use", "Acceptable use", "What BotBhai may and may not be used for (WhatsApp policy, TRAI, DPDP).",
    "సరైన వాడకం: మీకు మెసేజ్ చేసిన లేదా ఒప్పుకున్న కస్టమర్లకే పంపాలి. స్పామ్, కొనుగోలు చేసిన నంబర్ల లిస్టులు, పిల్లలకు మార్కెటింగ్ వద్దు.",
    `${sec("yourpart")}
<h2>Never use BotBhai to</h2>
<ul><li>Message people who never wrote to you or agreed to hear from you, or numbers bought, copied or scraped from anywhere.</li>
<li>Send offers to anyone who has not replied OFFERS, or to anyone who sent STOP.</li>
<li>Make unsolicited promotional calls or SMS (TRAI rules), or send anything false, threatening, hateful or illegal.</li>
<li>Collect data from children: if a customer says they are under 18, the bot stops and asks for a parent, and you deal with them in person.</li>
<li>Ask customers for passwords, OTPs, bank or card numbers. The bot never asks for them and you must not ask through it.</li></ul>
<h2>If it happens</h2>
<p>We may stop the service at once if it is used for spam (agreement section 5). WhatsApp can also limit or ban a number that breaks its rules; that is between you and Meta.</p>`],

  ["support", "Support and service levels", "How to reach us, and how fast we answer.",
    "సపోర్ట్: మా WhatsApp కి మెసేజ్ చేయండి. బాట్ పని చేయకపోతే వెంటనే చూస్తాం; డేటా ప్రశ్నలకు 7 రోజుల్లో జవాబు.",
    `<h2>How to reach us</h2>
<p>WhatsApp the Kalpa number on your invoice. One message is enough: say what happened and, if you can, send a screenshot. The owner app's Inbox also hands any customer chat to you at once when the customer asks for a person.</p>
<h2>What we promise today</h2>
<div class="tw"><table><thead><tr><th>What</th><th>Our promise</th><th>Where it's written</th></tr></thead><tbody>
<tr><td>Go live</td><td>Within ${P.terms.live_in_days} days of your price list and WhatsApp access, or your setup advance back</td><td>Agreement section 4</td></tr>
<tr><td>A data breach</td><td>We tell you without delay, within 24 hours of finding it</td><td>Agreement section 7</td></tr>
<tr><td>A question about your customers' data</td><td>Help you answer it; customer questions answered within 7 days</td><td>Agreement section 7, privacy notice</td></tr>
<tr><td>Stopping</td><td>Excel export within 7 days, data deleted within 30 days</td><td>Agreement section 7</td></tr>
</tbody></table></div>
<h2>Response targets (draft, not yet promised)</h2>
<ul><li>Bot not answering customers: we start on it within 2 hours, 9 AM to 9 PM IST.</li>
<li>Price, timing or holiday change: done within 1 working day.</li>
<li>Any other question: answered within 1 working day.</li></ul>
<p>We don't promise an uptime percentage: BotBhai runs on WhatsApp, Meta and cloud providers whose outages we don't control (agreement section 9).</p>`],

  ["refund", "Refunds and cancellation", "Setup advance, monthly fee, annual prepay and stopping.",
    `రీఫండ్: ${P.terms.live_in_days} రోజుల్లో లైవ్ కాకపోతే సెటప్ అడ్వాన్స్ పూర్తిగా వెనక్కి. నెలవారీ ఫీజు ఆపిన తర్వాతి నెల నుండి ఆగుతుంది.`,
    `<ul><li><b>Setup fee:</b> ${esc(P.terms.setup_split)}.</li>
<li><b>Go-live promise:</b> if we are not live within ${P.terms.live_in_days} days of your price list and WhatsApp access, we return your setup advance in full.</li>
<li><b>After go-live</b> the setup fee isn't refundable.</li>
<li><b>Monthly fee:</b> paid in advance by UPI. Stop with one WhatsApp; the fee stops from the next month. There is no lock-in on monthly plans.</li>
<li><b>Annual prepay:</b> ${esc(P.terms.annual_prepay)}. Full refund if you ask within 7 days of paying; no refund after that, and BotBhai keeps working until the end of the year you paid for. If the service doesn't work as agreed, your rights under the law stay the same.</li>
<li><b>Starter pack</b> is one-time, with nothing monthly.</li>
<li><b>WhatsApp fees</b> are paid by you directly to Meta, so we can't refund them; we never add a markup.</li></ul>
<h2>Prices</h2>${tiersTable()}`],

  ["data-retention", "Data retention", "How long each kind of data is kept, and when it is deleted.",
    "డేటా ఎంత కాలం: చాట్ మెసేజ్‌లు 180 రోజులు; బుకింగ్‌లు, లీడ్‌లు మీరు మా క్లయింట్‌గా ఉన్నంత వరకు; ఆపితే 30 రోజుల్లో తొలగింపు.",
    `<div class="tw"><table><thead><tr><th>Data</th><th>Kept for</th><th>Then</th></tr></thead><tbody>
<tr><td>Customer chat messages</td><td>180 days</td><td>Deleted by the daily clean-up</td></tr>
<tr><td>Bookings and leads</td><td>While you are our client, unless you ask for less</td><td>Deleted within 30 days after you stop</td></tr>
<tr><td>Access logs (who opened what)</td><td>1 year</td><td>Deleted</td></tr>
<tr><td>Bot error records</td><td>30 days</td><td>Deleted</td></tr>
<tr><td>WhatsApp fee records</td><td>13 months</td><td>Deleted</td></tr>
<tr><td>A customer who sends STOP</td><td>No more messages at once</td><td>Erased on request</td></tr>
<tr><td>Our invoices to you</td><td>As tax law requires</td><td>Kept even after you stop</td></tr>
</tbody></table></div>
<p>When you stop: on request we send you an Excel export within 7 days, then delete your customers' data within 30 days.</p>
<p class="note">Change coming: the DPDP Rules (from 13 May 2027) ask for some data and logs to be kept for at least 1 year, so chat messages may move from 180 to 365 days after the lawyer's read (roadmap A349). We will tell every salon before it changes.</p>`],

  ["incident-response", "Incident response", "What happens if data leaks or the service breaks.",
    "డేటా లీక్ అయితే: 24 గంటల్లోపు మీకు చెప్తాం, ఏం జరిగింది, ఏ డేటా, ఏం చేస్తున్నాం అని. మీ కస్టమర్లకు మీ అనుమతి లేకుండా మేము మెసేజ్ చేయం.",
    `<h2>If personal data may have leaked</h2>
<ol><li><b>Contain:</b> we change the leaked keys, switch off the part that leaks and sign out any stolen device.</li>
<li><b>Scope:</b> which system, which data, how many people, from when to when.</li>
<li><b>Tell you</b> without delay, within 24 hours of finding it: what happened, what data, and what we are doing. Then an update every 24 hours until it is closed.</li>
<li><b>Help you tell others:</b> as the Data Fiduciary, your salon tells affected customers and the Data Protection Board (the Rules ask for a detailed report within 72 hours). We give you ready templates in English and Telugu. We don't message your customers ourselves unless you ask in writing.</li>
<li><b>Keep evidence</b>, write up what happened, and add a test so the same gap can't return.</li></ol>
<h2>If the bot stops answering</h2>
<p>Our monitoring alerts us when the bot errors, and your customers' chats stay in your WhatsApp, so you can still answer them yourself from the owner app's Inbox. See <a href="support.html">support</a> for how fast we start on it.</p>
<h2>Practice</h2>
<p>We run a practice drill at least once a year and before 13 May 2027.</p>`],
];

function build() {
  const files = {};
  for (const [slug, title, , te, body] of PAGES) files[slug + ".html"] = page(slug, title, te, body);
  files["index.html"] = page("index", "Policies", "BotBhai పాలసీలు: ఒప్పందం, డేటా, రీఫండ్, సపోర్ట్. ప్రతి పేజీ పైన తెలుగు సారాంశం ఉంది.",
    `<ul class="list">${PAGES.map(([slug, title, blurb]) => `<li><a href="${slug}.html"><b>${esc(title)}</b><span>${esc(blurb)}</span></a></li>`).join("")}</ul>`);
  return files;
}

module.exports = { build, PAGES };
if (require.main === module) {
  const files = build();
  if (process.argv.includes("--check")) {
    const stale = Object.keys(files).filter((f) => !fs.existsSync(path.join(OUT, f)) || fs.readFileSync(path.join(OUT, f), "utf8") !== files[f]);
    if (stale.length) { console.error("web/legal out of date, run node tools/legal_pack.js: " + stale.join(", ")); process.exit(1); }
    console.log(`legal pack up to date (${Object.keys(files).length} pages)`);
  } else {
    fs.mkdirSync(OUT, { recursive: true });
    for (const [f, html] of Object.entries(files)) fs.writeFileSync(path.join(OUT, f), html);
    console.log(`wrote ${Object.keys(files).length} pages to web/legal/`);
  }
}
