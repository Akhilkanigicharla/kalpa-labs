// Map Story and Chart Story visit counter (1 Jan 2027). Same first-party, cookie-free counter as Tab Lifeboat
// (/tab-lifeboat/api/hit, logic in netlify/functions/_tlb/count.mjs): one count per page view and per click on a Buy button
// (/apps/pay/...), with the page name and the link's source tag only. No cookie, nothing kept in the browser, no ID.
// Skipped when the browser sends Global Privacy Control or Do Not Track, and anywhere but the Kalpa site.
(() => {
  if (location.hostname !== "kalpalabs.dpdns.org") return;
  if (navigator.globalPrivacyControl === true || navigator.doNotTrack === "1" || window.doNotTrack === "1") return;
  const seg = location.pathname.split("/")[1];
  const p = seg === "chart-story" ? "chart-story" : seg === "map-story" ? "map-story" : "";
  if (!p) return;
  const q = new URLSearchParams(location.search);
  let ref = "";
  try { if (document.referrer && new URL(document.referrer).hostname !== location.hostname) ref = new URL(document.referrer).hostname.replace(/^www\./, ""); } catch { /* no referrer */ }
  const s = (q.get("utm_source") || q.get("ref") || ref || "").slice(0, 32);
  const c = (q.get("utm_campaign") || "").slice(0, 32);
  const send = (e) => {
    const body = JSON.stringify({ e, p, s, c });
    fetch("/tab-lifeboat/api/hit", { method: "POST", body, keepalive: true, credentials: "omit", headers: { "content-type": "text/plain" } }).catch(() => {});
  };
  const wire = () => document.querySelectorAll('a[href^="/apps/pay/"]').forEach((a) => a.addEventListener("click", () => send("store"), { once: true }));
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", wire); else wire();
  send("view");
})();
