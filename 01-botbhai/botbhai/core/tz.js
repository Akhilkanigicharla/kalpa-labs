/*
 * BotBhai time zones — Kalpa Labs
 * A salon's wall clock in any IANA zone ("Asia/Kolkata", "Europe/London", "America/New_York"), DST included.
 * Pure JavaScript (Intl only), no dependencies; works in Node and the browser. Default zone: Asia/Kolkata (IST),
 * so a client config without `time_zone` behaves exactly as before.
 *
 *   offsetMs("Europe/London", Date.now())        → 0 in winter, 3600000 in summer
 *   wall("America/New_York", now)                 → { iso: "2026-12-23", min: 615 }  (date + minutes since midnight)
 *   toUtc("2026-03-29", 600, "Europe/London")     → UTC ms of 10:00 AM London wall time on that date
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.BotBhaiTz = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";
  const DEFAULT = "Asia/Kolkata";
  const IST_MS = 330 * 60000;
  const cache = new Map();

  // A zone name we can trust: Intl accepts it. Anything else (typos, hostile config) falls back to IST.
  function valid(tz) {
    if (typeof tz !== "string" || !tz || tz.length > 64 || !/^[A-Za-z_]+(\/[A-Za-z0-9_+\-]+){0,2}$|^UTC$/.test(tz)) return false;
    try { new Intl.DateTimeFormat("en-US", { timeZone: tz }); return true; } catch (e) { return false; }
  }
  function zone(tz) { return valid(tz) ? tz : DEFAULT; }

  function formatter(tz) {
    if (!cache.has(tz)) cache.set(tz, new Intl.DateTimeFormat("en-US", { timeZone: tz, hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit" }));
    return cache.get(tz);
  }
  // Offset of the zone from UTC at one instant, in ms (positive east of Greenwich).
  function offsetMs(tz, at) {
    const z = zone(tz); const ms = new Date(at === undefined ? Date.now() : at).getTime();
    if (z === DEFAULT) return IST_MS; // fast path: India has no DST
    const p = {}; for (const x of formatter(z).formatToParts(new Date(ms))) p[x.type] = x.value;
    const asUtc = Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour % 24, +p.minute, +p.second);
    return asUtc - Math.floor(ms / 1000) * 1000;
  }
  // Wall-clock date and minute of an instant in that zone.
  function wall(tz, at) {
    const ms = new Date(at === undefined ? Date.now() : at).getTime();
    const z = new Date(ms + offsetMs(tz, ms));
    return { iso: z.toISOString().slice(0, 10), min: z.getUTCHours() * 60 + z.getUTCMinutes() };
  }
  // UTC instant of a wall-clock time. DST edges: a time that doesn't exist (spring forward) moves forward by the gap;
  // a time that happens twice (fall back) takes the first. Offsets a day either side bracket any real transition.
  function toUtc(dateIso, minutes, tz) {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(dateIso || ""));
    if (!m || typeof minutes !== "number" || !isFinite(minutes)) return null;
    const naive = Date.UTC(+m[1], +m[2] - 1, +m[3], 0, 0) + minutes * 60000;
    const before = offsetMs(tz, naive - 864e5), after = offsetMs(tz, naive + 864e5);
    const ok = [naive - before, naive - after].filter((c) => c + offsetMs(tz, c) === naive);
    return ok.length ? Math.min.apply(null, ok) : naive - before;
  }
  return { DEFAULT, valid, zone, offsetMs, wall, toUtc };
});
