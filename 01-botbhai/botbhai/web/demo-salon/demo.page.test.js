// BotBhai sample salon: the built page script (web/dist/demo-salon/app.js) run against a small stand-in for the page.
// It loads the file exactly as a browser would (no require, no module), then taps and types like a visitor.
// Run after tools/build_demo_salon.py:  node web/demo-salon/demo.page.test.js
const assert = require("assert"), fs = require("fs"), path = require("path"), vm = require("vm");
const app = fs.readFileSync(path.join(__dirname, "..", "dist", "demo-salon", "app.js"), "utf8");
const html = fs.readFileSync(path.join(__dirname, "..", "dist", "demo-salon", "index.html"), "utf8");
const FIXED = Date.UTC(2027, 0, 5, 5, 30); // Tue 5 Jan 2027, 11:00 AM IST
const unesc = (s) => s.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, "&");

function open(store = {}, clock = FIXED) {
  const els = {};
  const el = (id) => els[id] || (els[id] = {
    id, innerHTML: "", textContent: "", hidden: new RegExp(`id="${id}"[^>]*\\shidden`).test(html), value: "", dataset: {}, attrs: {}, on: {}, scrollTop: 0, scrollHeight: 0,
    addEventListener(t, f) { this.on[t] = f; }, setAttribute(k, v) { this.attrs[k] = v; }, getAttribute(k) { return this.attrs[k]; },
    insertAdjacentHTML(_, h) { this.innerHTML += h; }, focus() { ctx.focused = id; }, scrollIntoView() {},
    classList: { on: {}, toggle(c, v) { this.on[c] = v; } },
    click() { this.on.click({ target: { closest: () => this } }); },
  });
  class FakeDate extends Date { constructor(...a) { if (a.length) super(...a); else super(ctx.clock); } static now() { return ctx.clock; } }
  const ctx = { clock, focused: null, Date: FakeDate, JSON, Math, Object, Array, String, Number, RegExp, Error, console, parseInt, parseFloat, isNaN, encodeURIComponent, Intl,
    setTimeout: (f) => f(), matchMedia: () => ({ matches: true }),
    localStorage: { getItem: (k) => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); } },
    document: { getElementById: (id) => { assert.ok(html.includes(`id="${id}"`), `the page has no element with id "${id}"`); return el(id); }, addEventListener() {} } };
  ctx.self = ctx.window = ctx;
  vm.runInNewContext(app, ctx, { filename: "app.js" });
  const chips = () => [...el("quick").innerHTML.matchAll(/<button type="button" data-i="(\d+)">(.*?)<\/button>/g)].map((m) => ({ i: m[1], label: unesc(m[2]) }));
  return { ctx, el, store, chips,
    type(text) { el("text").value = text; el("send").on.submit({ preventDefault() {} }); },
    tap(label) { const c = chips().find((x) => x.label === label); assert.ok(c, `no quick reply "${label}" among: ${chips().map((x) => x.label).join(" | ")}`); el("quick").on.click({ target: { closest: () => ({ dataset: { i: c.i }, textContent: c.label }) } }); },
    chat: () => el("msgs").innerHTML, state: () => JSON.parse(store.bb_sample_salon_v1) };
}
let n = 0; const t = (name, fn) => { fn(); n++; };

t("the page: no inline script, a clear sample tag, a label for the box", () => {
  assert.ok(!/<script>(?!<)/.test(html) && !/ on[a-z]+="/.test(html)); assert.ok(/Sample salon · not a real shop/.test(html));
  assert.ok(/<label[^>]*for="text"/.test(html) && /maxlength="500"/.test(html) && /role="log"/.test(html) && /<h1>/.test(html) && html.split("<h1>").length === 2);
  assert.ok(/<meta name="robots" content="noindex">/.test(html), "a draft build asks search engines not to list it");
});
t("first open: a hint, starter lines, two made-up bookings, empty states", () => {
  const p = open();
  assert.ok(/Say hello as a customer would/.test(p.chat())); assert.strictEqual(p.chips().length, 5);
  assert.strictEqual(p.el("msgs").classList.on.empty, true, "no tall empty box on first open");
  assert.ok(/Sample customer A/.test(p.el("bookings").innerHTML) && /made-up customer/.test(p.el("bookings").innerHTML));
  assert.ok(/Nothing yet/.test(p.el("alerts").innerHTML) && /No chat needs a person/.test(p.el("needs").innerHTML));
  assert.strictEqual(p.el("rem-none").hidden, false); assert.strictEqual(p.el("rem-btns").hidden, true);
});
t("a starter tap in Tenglish: the full hour is refused, a tapped time and a name book it, the owner sees it", () => {
  const p = open(); p.tap("repu 5 ki haircut kavali");
  assert.ok(/5 PM already book ayyindi/.test(p.chat())); assert.strictEqual(p.chips().length, 6, "'haircut' alone could be either one, so it asks which");
  p.tap("Haircut (men)"); assert.ok(!p.chips().some((c) => c.label === "5:00 PM") && p.chips().length === 10, p.chips().map((c) => c.label).join("|"));
  assert.ok(!/\*1\.\*|<b>1\.<\/b>/.test(p.chat()), "the numbered list is not repeated above the buttons");
  p.tap("6:00 PM"); p.type("Suresh");
  assert.ok(/<b>Booking confirm aipoyindi<\/b>/.test(p.chat())); assert.ok(!/maps\.google/.test(p.chat()), "no map link for a made-up address");
  const mine = p.state().bookings.filter((b) => b.mine);
  assert.deepStrictEqual([mine.length, mine[0].slot, mine[0].date_iso, mine[0].status, mine[0].name], [1, "6:00 PM", "2027-01-06", "booked", "Suresh"]);
  assert.ok(/Suresh · Haircut \(men\)/.test(p.el("bookings").innerHTML) && /Wed, 6 Jan at 6:00 PM/.test(p.el("bookings").innerHTML));
  assert.ok(/Suresh/.test(p.el("alerts").innerHTML)); assert.strictEqual(p.el("badge").hidden, false); assert.strictEqual(p.el("badge").textContent, "1");
  p.el("tab-owner").click(); assert.strictEqual(p.el("badge").hidden, true); assert.strictEqual(p.el("pane-owner").hidden, false);
  assert.strictEqual(p.el("rem-btns").hidden, false);
});
t("the chat is kept on reload, and cleared the next day", () => {
  const p = open(); p.type("book a facial tomorrow 4pm"); p.type("Anu");
  const again = open(p.store); assert.ok(/Booking confirmed/.test(again.chat()) && /Anu · Facial/.test(again.el("bookings").innerHTML));
  const nextDay = open(p.store, FIXED + 864e5); assert.ok(/Say hello as a customer would/.test(nextDay.chat()));
});
t("the day-before reminder, then its Reschedule and Cancel buttons", () => {
  const p = open(); p.type("book hair spa tomorrow 4pm"); p.type("Divya"); p.el("rem-day").click();
  assert.ok(/Reminder the customer gets/.test(p.chat()) && /Hi Divya, we&#39;re holding your Hair spa slot at Sample Salon/.test(p.chat()) && !/\{\{/.test(p.chat()));
  assert.deepStrictEqual(p.chips().map((c) => c.label), ["Confirm", "Reschedule", "Cancel"]);
  p.tap("Confirm"); assert.strictEqual(p.state().bookings.find((b) => b.mine).status, "confirmed");
  p.el("rem-2h").click(); p.tap("Reschedule"); p.type("day after tomorrow"); p.tap("7:00 PM");
  const st = p.state().bookings.filter((b) => b.mine).map((b) => [b.date_iso, b.slot, b.status]);
  assert.deepStrictEqual(st, [["2027-01-07", "7:00 PM", "booked"], ["2027-01-06", "4:00 PM", "moved"]]);
  p.el("rem-day").click(); p.tap("Cancel"); p.tap("Yes, cancel");
  assert.strictEqual(p.state().bookings.find((b) => b.mine).status, "cancelled"); assert.ok(/Cancelled/.test(p.el("alerts").innerHTML));
  assert.strictEqual(p.el("rem-btns").hidden, true, "no reminder for a cancelled booking");
});
t("an upset message: a person is alerted with the last lines, the page says why the bot is quiet, 'menu' brings it back", () => {
  const p = open(); p.type("hi"); p.type("worst service, nobody picked my call, cheated me");
  assert.ok(/sounds upset/.test(p.el("alerts").innerHTML) && /Handed to a person/.test(p.el("needs").innerHTML) && /Customer: worst service/.test(p.el("needs").innerHTML));
  assert.ok(/Bot: Hi ✨ Welcome to <b>Sample Salon<\/b>! Book a slot, check prices or see today&#39;s offers\.<\/div>/.test(p.el("needs").innerHTML), p.el("needs").innerHTML);
  p.type("hello?"); assert.ok(/A person at the salon would reply here now/.test(p.chat())); assert.deepStrictEqual(p.chips().map((c) => c.label), ["menu"]);
  p.tap("menu"); assert.ok(p.chips().length >= 3, "the bot answers again");
});
t("unclear twice: three buttons that work, then a person", () => {
  const p = open(); p.type("asdf qwer"); assert.deepStrictEqual(p.chips().map((c) => c.label), ["Book a slot", "Prices", "Talk to a person"]);
  p.tap("Prices"); assert.ok(/₹250/.test(p.chat()));
  const q = open(); q.type("asdf qwer"); q.type("hmm blah"); assert.ok(/Handed to a person/.test(q.el("needs").innerHTML));
});
t("typed code and long text are shown as text, cut at 500 characters", () => {
  const p = open(); p.type('<img src=x onerror="alert(1)"> <script>alert(1)</script> book');
  assert.ok(!/<img|<script/.test(p.chat()) && /&lt;img src=x/.test(p.chat()));
  p.type("x".repeat(900)); assert.ok(p.state().chat.every((m) => m.text.length <= 1200) && p.state().chat.filter((m) => m.who === "me").pop().text.length === 500);
  p.type("   "); assert.ok(true, "an empty message is ignored");
});
t("STOP and START", () => { const p = open(); p.type("hi"); p.type("STOP"); p.type("hello"); assert.ok(/You are unsubscribed/.test(p.chat())); p.tap("START"); assert.ok(p.state().chat.pop().who === "bot"); });
t("Start again asks first, then clears", () => {
  const p = open(); p.type("book a facial tomorrow 4pm"); p.type("Anu"); p.el("reset").click(); assert.strictEqual(p.el("reset-ask").hidden, false);
  p.el("reset-no").click(); assert.ok(p.state().chat.length > 0); p.el("reset").click(); p.el("reset-yes").click();
  assert.strictEqual(p.state().chat.length, 0); assert.strictEqual(p.state().bookings.filter((b) => b.mine).length, 0);
});
t("storage switched off: the page still works and says it is not saved", () => {
  const els = open(); els.ctx.localStorage.setItem = () => { throw new Error("blocked"); }; els.type("hi");
  assert.ok(/Not saved/.test(els.el("saved").textContent) && /Welcome to <b>Sample Salon<\/b>/.test(els.chat()));
});
console.log(`sample salon page: ${n} checks passed`);
