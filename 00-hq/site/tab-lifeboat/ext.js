// Tab Lifeboat web pages (2.7): the few helpers the share page (/tab-lifeboat/s/) and the invite page
// (/tab-lifeboat/invite/) both need. Talks to the extension only through chrome.runtime.sendMessage, which Chrome offers
// a page only when an installed extension lists that page in externally_connectable (ours: kalpalabs.dpdns.org/tab-lifeboat/).
(() => {
  "use strict";
  const EXT = "kkdmhgljkdoclnifiegbiaklgjmnbfcc";
  const STORE = `https://chromewebstore.google.com/detail/tab-lifeboat/${EXT}`;
  const REF_RE = /^[A-HJ-NP-Z2-9]{8}$/;

  /** Send one message to Tab Lifeboat; resolves to its answer, or null if it isn't installed or doesn't answer in time. */
  const ask = (msg, ms = 1500) => new Promise((done) => {
    const rt = globalThis.chrome && globalThis.chrome.runtime;
    if (!rt || typeof rt.sendMessage !== "function") return done(null);
    let over = false;
    const timer = setTimeout(() => { over = true; done(null); }, ms);
    try {
      rt.sendMessage(EXT, msg, (r) => {
        void (globalThis.chrome.runtime && globalThis.chrome.runtime.lastError);   // read it so Chrome doesn't log "unchecked"
        if (over) return;
        over = true; clearTimeout(timer); done(r && typeof r === "object" ? r : null);
      });
    } catch { if (!over) { over = true; clearTimeout(timer); done(null); } }
  });
  const T = (id) => (globalThis.TLBT ? globalThis.TLBT.t(id) : id === "copied" ? "Copied" : "Selected: copy it");
  const isUs = (r) => !!(r && r.ok === true && r.app === "tab-lifeboat");

  /** Copy text; if the clipboard is blocked, select the text on the page so the person can copy it by hand. */
  async function copyText(btn, text, shown, label) {
    try { await navigator.clipboard.writeText(text); btn.textContent = T("copied"); }
    catch {
      try { const r = document.createRange(); r.selectNodeContents(shown); const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r); } catch { /* nothing to select */ }
      btn.textContent = T("selected");
    }
    clearTimeout(btn._t); btn._t = setTimeout(() => { btn.textContent = label; }, 2500);
  }

  globalThis.TLBExt = Object.freeze({ EXT, STORE, REF_RE, ask, isUs, copyText });
})();
