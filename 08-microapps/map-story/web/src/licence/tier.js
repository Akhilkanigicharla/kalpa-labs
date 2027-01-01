// Pro unlock for the studio. The app checkout (/apps/pay/<item>/) saves a server-signed unlock in this browser
// (localStorage "kalpa-unlock:<unlocks>"); the signature is HMAC-SHA256 with APP_UNLOCK_SECRET, which never leaves the server,
// so the studio asks POST /apps/api/unlock whether a stored unlock is real, unrefunded and still running.
// A good answer is cached for 7 days so Pro keeps working offline; a refund or end date ends it at the next check.
// Honest limit (spec): the video is made in the browser, so this gate stops honest mistakes and casual copying, not a
// determined developer. What Pro sells is the licence, 1080p/4K, the night look and the Claude skill download.

export const PRO_UNLOCKS = ["mapstory-pro", "mapstory-pass"];
export const CACHE_KEY = "kalpa-mapstory-licence";
export const GRACE_MS = 7 * 24 * 3600 * 1000;

const read = (storage, k) => { try { return storage.getItem(k); } catch { return null; } };
const write = (storage, k, v) => { try { if (v == null) storage.removeItem(k); else storage.setItem(k, v); } catch { /* storage blocked */ } };

// Shape check only (the server checks the signature). Same shape rules as pay-core checkUnlock.
export function validShape(u) {
  return !!u && typeof u === "object" && typeof u.item === "string" && /^[a-z-]{2,30}$/.test(u.item) && typeof u.pid === "string"
    && /^(pay_|pp_|dd_)[A-Za-z0-9]{6,40}$/.test(u.pid) && Number.isSafeInteger(u.exp) && u.exp >= 0 && /^[a-f0-9]{64}$/.test(String(u.sig));
}

export function storedUnlocks(storage) {
  const out = [];
  for (const name of PRO_UNLOCKS) {
    let u = null;
    try { u = JSON.parse(read(storage, "kalpa-unlock:" + name) || "null"); } catch { u = null; }
    if (validShape(u)) out.push(u);
  }
  // A lifetime unlock first: it never needs a date check.
  return out.sort((a, b) => (a.exp === 0 ? -1 : 0) - (b.exp === 0 ? -1 : 0));
}

// exp is milliseconds, as the checkout signs it (pay-core issue: paidAt + days * DAY); 0 = for ever.
const DAY_MS = 86400000;
const expired = (u, now) => u.exp > 0 && u.exp <= now;

// Returns {pro, item, exp, why}. why: "checked" | "cached" | "offline" | "none" | "refunded" | "expired" | "refused" | "off".
export async function checkPro({ storage, fetchImpl = fetch, now = Date.now(), timeoutMs = 6000 } = {}) {
  const list = storedUnlocks(storage);
  if (!list.length) { write(storage, CACHE_KEY, null); return { pro: false, why: "none" }; }
  let cache = null;
  try { cache = JSON.parse(read(storage, CACHE_KEY) || "null"); } catch { cache = null; }
  let last = { pro: false, why: "refused" };
  for (const u of list) {
    if (expired(u, now)) { last = { pro: false, why: "expired", item: u.item, exp: u.exp }; continue; }
    const fresh = cache && cache.pid === u.pid && cache.item === u.item && cache.at <= now && now - cache.at < GRACE_MS;
    let r;
    try {
      const res = await fetchImpl("/apps/api/unlock", {
        method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ unlock: u }),
        signal: typeof AbortSignal !== "undefined" && AbortSignal.timeout ? AbortSignal.timeout(timeoutMs) : undefined,
      });
      if (res.status === 503) { last = { pro: false, why: "off" }; continue; }
      if (!res.ok && res.status !== 200) throw new Error(String(res.status));
      r = await res.json();
    } catch {
      // No answer (offline, slow, 429): a recent good check still counts for up to 7 days.
      if (fresh) return { pro: true, why: "offline", item: u.item, exp: u.exp };
      last = { pro: false, why: "offline", item: u.item };
      continue;
    }
    if (r && r.ok === true) {
      write(storage, CACHE_KEY, JSON.stringify({ pid: u.pid, item: u.item, at: now }));
      return { pro: true, why: "checked", item: u.item, exp: u.exp };
    }
    last = { pro: false, why: r && r.refunded ? "refunded" : r && r.expired ? "expired" : "refused", item: u.item, exp: u.exp };
    if (cache && cache.pid === u.pid) { write(storage, CACHE_KEY, null); cache = null; }
  }
  return last;
}

// Plain words for the Pro chip and sheet.
export function describe(state, now = Date.now()) {
  if (state.pro) {
    if (state.exp > 0) {
      const days = Math.max(0, Math.ceil((state.exp - now) / DAY_MS));
      return `Pro, ${days} day${days === 1 ? "" : "s"} left`;
    }
    return "Pro";
  }
  return {
    none: "Free",
    expired: "Free · your Pro pass has ended",
    refunded: "Free · this payment was refunded",
    refused: "Free",
    offline: "Free · can't check your Pro right now",
    off: "Free",
  }[state.why] || "Free";
}

// After a restore on the Pro sheet: save the signed unlock the server sent back, the same way the pay page does.
export function saveUnlock(storage, unlock) {
  if (!validShape(unlock) || !PRO_UNLOCKS.includes(unlock.item)) return false;
  write(storage, "kalpa-unlock:" + unlock.item, JSON.stringify(unlock));
  return true;
}
