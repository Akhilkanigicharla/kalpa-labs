// Tab Lifeboat Pro thank-you page (v2.6). Dodo sends the buyer here with status, payment_id or subscription_id and email.
// It asks our server for the licence key (the email must match the purchase), hands it to the extension (manifest
// externally_connectable allows only this site), and if the extension isn't in this browser, shows the key to paste.
(() => {
  const EXT = ["kkdmhgljkdoclnifiegbiaklgjmnbfcc"];   // Chrome Web Store id; Edge Add-ons id added when listed there
  // Dodo's return_url values, kept for this tab only, so a reload still finds the purchase after the address is cleaned.
  const q = new URLSearchParams(location.search); const KEEP = "tlb-thanks";
  let ids = { payment_id: q.get("payment_id") || "", subscription_id: q.get("subscription_id") || "", email: q.get("email") || "", status: q.get("status") || "" };
  try { if (ids.payment_id || ids.subscription_id) sessionStorage.setItem(KEEP, JSON.stringify(ids)); else ids = { ...ids, ...JSON.parse(sessionStorage.getItem(KEEP) || "{}") }; } catch { /* private mode: no reload memory */ }
  const status = ids.status; delete ids.status;
  const $ = (id) => document.getElementById(id);
  const say = (title, line, mark = "…", ok = false) => { $("title").textContent = title; $("line").textContent = line; $("mark").textContent = mark; $("mark").classList.toggle("ok", ok); };
  // Keep the payment id and email out of the address bar and history once read.
  try { history.replaceState(null, "", location.pathname); } catch { /* ignore */ }

  if (ids.subscription_id) $("cancel-line").hidden = false;   // only subscriptions have anything to cancel
  if (!ids.payment_id && !ids.subscription_id) return say("We couldn't find your purchase", "Paste the licence key from your Dodo Payments email into Tab Lifeboat, under Pro. Or write to us and we'll help.", "?");
  if (/^(failed|cancelled)$/i.test(status)) return say("The payment didn't go through", "Nothing was charged for this attempt. You can try again from Tab Lifeboat, under Pro.", "!");

  const handOver = (key) => new Promise((done) => {
    const rt = globalThis.chrome && chrome.runtime && chrome.runtime.sendMessage;
    if (!rt) return done(false);
    let left = EXT.length;
    for (const id of EXT) {
      try {
        chrome.runtime.sendMessage(id, { type: "licence-set", key }, (r) => { void chrome.runtime.lastError; if (r && r.ok) done(true); else if (--left === 0) done(false); });
      } catch { if (--left === 0) done(false); }
    }
  });
  const showKey = (key) => {
    $("key").textContent = key; $("keybox").hidden = false;
    $("copy").onclick = async () => { try { await navigator.clipboard.writeText(key); $("copy").textContent = "Copied"; } catch { $("copy").textContent = "Select the key and copy it"; } };
  };

  let tries = 0;
  const tick = async () => {
    tries++;
    const r = await fetch(`/tlb/api/key?${new URLSearchParams(ids)}`, { cache: "no-store", credentials: "omit" }).then((x) => x.json()).catch(() => ({ state: "offline" }));
    switch (r.state) {
      case "ready": {
        const given = await handOver(r.key);
        if (given) { say("Payment complete", "Tab Lifeboat Pro is on. Tab Lifeboat has opened a page that shows what's unlocked and the one step that makes it worth it.", "✓", true); return; }
        say("Payment complete", "Here is your licence key. Paste it into Tab Lifeboat to turn Pro on. The licence key in your email from Dodo Payments works too.", "✓", true);
        return showKey(r.key);
      }
      case "refunded": return say("This purchase was refunded", "Pro is not active for it. Everything you saved in Tab Lifeboat stays.", "i");
      case "failed": case "cancelled": return say("The payment didn't go through", "Nothing was charged for this attempt. You can try again from Tab Lifeboat, under Pro.", "!");
      case "processing": say("Payment received, confirming with your bank", "UPI and bank payments can take a few minutes. You can close this page: your key also comes by email."); break;
      default: say("Getting your Pro key ready", "This takes a few seconds after the payment.");
    }
    if (tries < 40) setTimeout(tick, tries < 15 ? 2000 : 6000);
    else say("Your key is on its way", "It's taking longer than usual. Paste the licence key from your Dodo Payments email into Tab Lifeboat, under Pro; you can close this page.", "…");
  };
  void tick();
})();
