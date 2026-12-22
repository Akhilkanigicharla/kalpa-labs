// Tab Lifeboat web pages (2.7, 22 Dec 2026: "all our products are world wide"): the share page and the invite page
// speak the visitor's language, the same 12 languages as the extension (plus English). Loaded after i18n-langs.js.
// Static text: an element with data-i18n="id" gets the text; data-i18n-rich="id" keeps its one child element
// (a link or bold word) and fills it with the part of the text between [ and ]. Dynamic text: TLBT.t(id, …values)
// with {1}, {2} …, and TLBT.n(id, count, …values) for counted text ({n} is the number, in the visitor's digits).
// Anything missing stays in English, so a missing line never breaks a page. Text only: nothing here uses innerHTML.
(() => {
  "use strict";
  const EN = {
    // share page
    brandShared: "Shared with Tab Lifeboat", sharedTabs: "Shared tabs", reading: "Reading the shared tabs…",
    openAll: "Open all in Tab Lifeboat", getFreeAll: "Get Tab Lifeboat (free) to open all tabs in one tap",
    oneTabNote: "Browsers allow only one new tab per tap from a web page, so each link below opens one tab. Tab Lifeboat opens them all, in their groups.",
    inviteLbl: "Your friend's invite code: you get 7 extra days of Pro with it.", copyCode: "Copy code",
    afterAdd: "After you add Tab Lifeboat, [use your invite here].", getFree: "Get Tab Lifeboat (free)",
    privacyShare: "Your tabs are inside this link. They are not stored on our server. Questions:",
    emptyT: "There are no tabs in this link", emptyL: "This page opens tab lists shared from Tab Lifeboat, and this link has none in it.", emptyW: "Ask your friend to send the share link again.",
    badT: "This share link didn't open", badL: "Part of the link is missing or changed. This often happens when a long link is copied in pieces.", badW: "Ask your friend to send it again, and open it by tapping the whole link.",
    bigT: "This share link is too big to open", bigL: "A share can hold up to 100 tabs in 20 groups.", bigW: "Ask your friend to share a smaller group of tabs.",
    noTabsT: "No tabs could be opened from this link", noTabsL: "Only web pages (addresses starting with http or https) can be shared, and this link had none.", noTabsW: "Ask your friend to send the tabs again.",
    newerT: "This link is from a newer Tab Lifeboat", newerL: "This page can't read it yet.", newerW: "Reload this page in a minute. If it still doesn't open, ask your friend to send it again.",
    oldT: "This browser can't open share links", oldL: "It is missing a part that unpacks the link.", oldW: "Open the same link in a recent Chrome, Edge, Firefox or Safari.",
    unnamedGroup: "Unnamed {1} group", notInGroup: "Not in a group",
    grey: "grey", blue: "blue", red: "red", yellow: "yellow", green: "green", pink: "pink", purple: "purple", cyan: "cyan", orange: "orange",
    tabs: ["{n} tab", "{n} tabs"], groups: ["{n} group", "{n} groups"], tabsInGroups: "{1} in {2}", plusLoose: ", plus tabs not in a group",
    dropped: ["{n} link was left out because it isn't a web page.", "{n} links were left out because they aren't web pages."],
    cut: "Only the first {1} tabs are shown.", opensNew: " (opens a new tab)", sending: "Sending to Tab Lifeboat…",
    checkApp: "Check Tab Lifeboat: tap Open all there.",
    noAnswerShare: "Tab Lifeboat didn't answer. Update it from the Chrome Web Store, or open the links below one by one.",
    getWithCode: "Get Tab Lifeboat (free): 7 extra days of Pro with code {1}", ready: ["{n} shared tab ready.", "{n} shared tabs ready."],
    // invite page
    invited: "You're invited",
    inviteIntro: "Your friend invited you to Tab Lifeboat: save every tab and tab group in one click, share them on WhatsApp. Free. With this code you get 7 extra days of Pro.",
    yourCode: "Your invite code", missingCode: "This invite link is missing its code. Ask your friend to send it again. You can still add Tab Lifeboat for free.",
    useInvite: "Use my invite", addFree: "Add to Chrome, free",
    afterInvite: "After you add it, come back to this page and tap [Use my invite]. The button shows up here by itself.",
    privacyInvite: "No account needed. Your tabs stay on your computer. Questions:",
    used: "This Tab Lifeboat has already used an invite code. Each install can use one.",
    own: "That's your own code. Send this link to a friend instead: when they buy Pro, you get 30 days of Pro.",
    badCode: "Tab Lifeboat didn't accept this code. Ask your friend to send the invite link again.",
    hasNoCode: "Tab Lifeboat is already in this browser. This link has no code to use.",
    done: "Done: {n} extra days of Pro are on. Open Tab Lifeboat to see them.", inviteUsed: "Invite used", inviteOn: "Your invite is on",
    noAnswerInvite: "Tab Lifeboat didn't answer. Update it from the Chrome Web Store, then try again.",
    // both
    copied: "Copied", selected: "Selected: copy it",
  };
  const LANGS = globalThis.TLB_LANGS || {};
  const lang = (() => {
    const want = (navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || "en"]);
    for (const l of want) { const k = String(l).toLowerCase().split("-")[0]; if (k === "en") return "en"; if (LANGS[k]) return k; }
    return "en";
  })();
  const D = lang === "en" ? EN : LANGS[lang];
  const pick = (id) => (D && D[id] !== undefined ? D[id] : EN[id]);
  const fill = (s, vals) => String(s).replace(/\{(\d)\}/g, (m, d) => (vals[Number(d) - 1] ?? m));
  const t = (id, ...vals) => { const v = pick(id); return fill(Array.isArray(v) ? v[v.length - 1] : v ?? id, vals); };
  const n = (id, count, ...vals) => {
    const v = pick(id); let f = v;
    if (Array.isArray(v)) {
      const r = new Intl.PluralRules(lang).select(count);
      f = v.length === 3 ? (r === "one" ? v[0] : r === "few" ? v[1] : v[2]) : (r === "one" ? v[0] : v[1]);
    }
    return fill(String(f ?? id).replace(/\{n\}/g, count.toLocaleString(lang)), vals);
  };
  function rich(el, text) {
    const kid = el.firstElementChild; const m = /^([\s\S]*?)\[([\s\S]*?)\]([\s\S]*)$/.exec(text);
    if (!kid || !m) { el.textContent = text.replace(/[[\]]/g, ""); return; }
    kid.textContent = m[2]; el.replaceChildren(document.createTextNode(m[1]), kid, document.createTextNode(m[3]));
  }
  function apply() {
    document.documentElement.lang = lang;
    for (const el of document.querySelectorAll("[data-i18n]")) el.textContent = t(el.dataset.i18n);
    for (const el of document.querySelectorAll("[data-i18n-rich]")) rich(el, t(el.dataset.i18nRich));
  }
  if (globalThis.document) apply();   // scripts are deferred, so the page is already parsed
  globalThis.TLBT = Object.freeze({ lang, t, n, EN });
})();
