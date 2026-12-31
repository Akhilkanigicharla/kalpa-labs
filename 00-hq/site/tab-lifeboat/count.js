// Tab Lifeboat visit counter (24 Dec 2026). Sends one count per page view and per click on a Chrome Web Store button to
// /tab-lifeboat/api/hit on the Kalpa site: only the page name, the link's source tag (utm_source or ref) and campaign.
// No cookie, nothing kept in the browser, no ID. Skipped when the browser sends Global Privacy Control or Do Not Track,
// and anywhere but the Kalpa site. Store links get utm tags so the Chrome Web Store dashboard can show where installs came from.
(() => {
  if (location.hostname !== "kalpalabs.dpdns.org") return;
  const off = navigator.globalPrivacyControl === true || navigator.doNotTrack === "1" || window.doNotTrack === "1";
  const q = new URLSearchParams(location.search);
  const s = (q.get("utm_source") || q.get("ref") || (document.referrer && new URL(document.referrer).hostname !== location.hostname ? new URL(document.referrer).hostname.replace(/^www\./, "") : "") || "").slice(0, 32);
  const c = (q.get("utm_campaign") || "").slice(0, 32);
  const file = location.pathname.replace(/^\/tab-lifeboat\/?/, "").replace(/\.html$/, "").replace(/\/index$/, "").replace(/\/$/, "");
  const p = file === "" || file === "index" ? "home" : file.split("/")[0];
  const send = (e) => {
    if (off) return;
    const body = JSON.stringify({ e, p, s, c });
    // fetch with keepalive survives the click that opens the store, and stays same-origin (CSP connect-src 'self')
    fetch("/tab-lifeboat/api/hit", { method: "POST", body, keepalive: true, credentials: "omit", headers: { "content-type": "text/plain" } }).catch(() => {});
  };
  const tagStore = () => document.querySelectorAll('a[href^="https://chromewebstore.google.com/"]').forEach((a) => {
    try { const u = new URL(a.href); u.searchParams.set("utm_source", "kalpa-site"); u.searchParams.set("utm_medium", p); if (s) u.searchParams.set("utm_campaign", s); a.href = u.toString(); } catch { /* keep the link as it was */ }
    a.addEventListener("click", () => send("store"), { once: true });
  });
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", tagStore); else tagStore();
  send("view");
})();
