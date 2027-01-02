/*
 * BotBhai sample salon: the made-up shop a visitor books in — Kalpa Labs
 * Built from the real salon setup (setups/salon), so services, prices, languages and flows are the product's own.
 * Only what would look like a real business is replaced: the name, the address and the phone number are plainly
 * made up, and the day has a slot every hour so a visitor can see "that time is taken" as well as a booking.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.BotBhaiSample = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";
  const SLOTS = ["10:00 AM", "11:00 AM", "12:00 PM", "1:00 PM", "2:00 PM", "3:00 PM", "4:00 PM", "5:00 PM", "6:00 PM", "7:00 PM", "8:00 PM"];
  function config(base) {
    const c = JSON.parse(JSON.stringify(base));
    c.id = "samplesalon"; c.business = "Sample Salon"; c.address = "12 Sample Road, Sampletown (a made-up address)";
    c.phone = "the salon's own number"; c.hours = "Every day 10:00 AM – 9:00 PM"; c.capacity = 2; c.holidays = []; c.closed_weekdays = [];
    c.steps = c.steps.map((s) => (s.field === "slot" ? Object.assign({}, s, { choices: SLOTS.slice() }) : s));
    return c;
  }
  // Two made-up customers already hold tomorrow 5:00 PM, so that hour is full (2 chairs) and the bot offers the nearest.
  function seed(tomorrowIso, tomorrowLabel) {
    const day = { date: tomorrowLabel, date_iso: tomorrowIso, slot: "5:00 PM", status: "booked", sample: true };
    const one = (name, service, i) => Object.assign({ id: "seed" + i, name, service }, day);
    return [one("Sample customer A", "Haircut (men)", 0), one("Sample customer B", "Hair spa", 1)];
  }
  return { config, seed, SLOTS };
});
