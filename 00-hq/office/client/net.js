// Shared by both pages: ask our own Worker for data, and go back to the sign-in page when the session has ended.
window.office = (() => {
  const go = r => { if (r.status === 401) location.replace("/"); return r; };
  const get = async path => { const r = go(await fetch(path, { credentials: "same-origin", cache: "no-store" })); if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); };
  const post = async (path, body) => {
    const r = go(await fetch(path, { method: "POST", credentials: "same-origin", headers: { "content-type": "application/json" }, body: JSON.stringify(body) }));
    if (!r.ok) throw new Error("HTTP " + r.status); return r.json();
  };
  // Asks again on a timer, and at once when the page comes back to the front; never while it is hidden.
  const every = (ms, fn) => { let last = Date.now(); const run = () => { last = Date.now(); fn(); };
    setInterval(() => { if (!document.hidden) run(); }, ms);
    document.addEventListener("visibilitychange", () => { if (!document.hidden && Date.now() - last > 15000) run(); }); };
  return { get, post, every };
})();
