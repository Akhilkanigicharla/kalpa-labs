/* Agent Team Template: the live dashboard demo on the product page (24 Dec 2026). Runs only in this browser on sample
   data: no network, no storage, no tracking. Approve (with a 5-second undo), Send back with a note, Read a draft and
   "Run the team now", which plays a run: the queue's top task is drafted, checked and waits for review, with a notice.
   Text is always set with textContent. Motion stops when the visitor asks for reduced motion. */
(function () {
  "use strict";
  var root = document.getElementById("at-demo");
  if (!root) return;
  var reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var T0 = Date.now(), min = 60000;
  var S = {
    tasks: [
      { id: "T0014", owner: "Quill", pri: "P1", title: "Write 5 launch posts for the spring offer", status: "review", at: T0 - 12 * min, draft: "1. Spring is here, and so is our 20% bundle.\n2. Three ways customers use the bundle.\n3. Behind the scenes: how we pack each order.\n4. The question we hear every week.\n5. Last call: the offer ends Sunday.\n\nPrices come from company/PROFILE.md." },
      { id: "T0013", owner: "Chief", pri: "P2", title: "Weekly status report for the founder", status: "review", at: T0 - 40 * min, draft: "Week 51\n\nDone: pricing page copy, three customer replies drafted.\nWaiting for you: T0014.\nRisk: the supplier date is UNVERIFIED (not in the files)." },
      { id: "T0015", owner: "Forge", pri: "P0", title: "Test plan for the new checkout page", status: "todo", at: T0 - 90 * min, draft: "1. Pay twice in a row (double tap).\n2. Capital letters in the email.\n3. An apostrophe in the name.\n4. Signal lost after paying.\n5. Refund, then open the product again." },
      { id: "T0016", owner: "Spark", pri: "P2", title: "Content calendar for January (12 posts)", status: "todo", at: T0 - 120 * min, notes: "Checker: 9 of 12 items found. Write all 12.", draft: "Week 1: three posts on New Year goals...\nWeek 2: ..." },
      { id: "T0011", owner: "Quill", pri: "P2", title: "FAQ answers for the shipping page", status: "done", at: T0 - 300 * min, draft: "Q: How long does shipping take?\nA: 3 to 5 working days (from company/PROFILE.md)." },
      { id: "T0009", owner: "Spark", pri: "P2", title: "Cold email to 50 shops", status: "rejected", at: T0 - 600 * min, notes: "Checker: the task asks for personal data of real people. Rewrite it without phone numbers." },
    ],
    runs: [{ name: "agents", how: "schedule", state: "success", at: T0 - 15 * min, secs: 212 }, { name: "inbox", how: "issue comment", state: "success", at: T0 - 52 * min, secs: 9 },
      { name: "agents", how: "schedule", state: "failure", at: T0 - 375 * min, secs: 64, retry: 2 }, { name: "digest", how: "schedule", state: "success", at: T0 - 420 * min, secs: 6 }],
    audit: [["approved", "T0011 · dashboard"], ["model call", "gpt-oss-120b · 429, waited 3 s, retried"], ["task checked", "T0014 · review"], ["notice sent", "T0014 · telegram"]],
    calls: 23, notice: "Telegram · Draft ready for you: T0014 · Write 5 launch posts. [Approve] [Send back]", lastOk: T0, running: false,
  };

  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; }
  function btn(text, cls, fn, label) { var b = el("button", "btn small " + (cls || ""), text); b.type = "button"; if (label) b.setAttribute("aria-label", label); b.addEventListener("click", fn); return b; }
  function ago(t) { var s = Math.max(0, Math.round((Date.now() - t) / 1000)); return s < 45 ? "just now" : s < 3600 ? Math.round(s / 60) + " min ago" : Math.round(s / 3600) + " h ago"; }
  function find(id) { for (var i = 0; i < S.tasks.length; i++) if (S.tasks[i].id === id) return S.tasks[i]; return null; }
  function log(what, detail) { S.audit.push([what, detail]); if (S.audit.length > 30) S.audit.shift(); }

  var toastBox = el("div", "toasts"); toastBox.setAttribute("aria-live", "polite"); document.body.appendChild(toastBox);
  function toast(text, action) {
    var t = el("div", "toast"), timer = 0;
    t.appendChild(el("span", "", text));
    function close() { clearTimeout(timer); if (t.parentNode) t.parentNode.removeChild(t); }
    if (action) t.appendChild(btn(action.label, "", function () { close(); action.fn(); }));
    var x = btn("×", "x", close, "Close message"); t.appendChild(x);
    toastBox.appendChild(t);
    timer = setTimeout(close, action ? 5000 : 4000);
    return close;
  }

  function dialog(title, bodyNode, okText, onOk) {
    var d = el("dialog", "at-dialog"), h = el("h3", "", title), row = el("div", "row end");
    d.setAttribute("aria-label", title);
    d.appendChild(h); d.appendChild(bodyNode);
    row.appendChild(btn(okText ? "Cancel" : "Close", "", function () { d.close(); }));
    if (okText) row.appendChild(btn(okText, "primary", function () { if (onOk() !== false) d.close(); }));
    d.appendChild(row);
    d.addEventListener("close", function () { d.remove(); });
    document.body.appendChild(d);
    if (d.showModal) d.showModal(); else d.setAttribute("open", "");
    return d;
  }

  function read(t) { var pre = el("pre", "draft", t.draft || ""); pre.tabIndex = 0; dialog(t.id + " · " + t.title, pre); }

  function approve(t) {
    var undone = false;
    t.pending = true; render();
    toast("Approving " + t.id + " in 5 seconds.", { label: "Undo", fn: function () { undone = true; t.pending = false; render(); toast("Kept waiting: " + t.id); } });
    setTimeout(function () {
      if (undone) return;
      t.pending = false; t.status = "done"; t.at = Date.now(); log("approved", t.id + " · dashboard"); S.lastOk = Date.now(); render();
      toast("Approved " + t.id + ". In your repository this runs the inbox workflow.");
    }, 5000);
  }

  function sendBack(t) {
    var box = el("div"), lab = el("label", "", "What should change?"), ta = el("textarea"), err = el("p", "err small");
    ta.id = "at-note"; lab.htmlFor = "at-note"; ta.rows = 3; ta.maxLength = 1500; ta.placeholder = "e.g. shorter, and use the prices from the offer doc";
    err.setAttribute("role", "alert");
    box.appendChild(lab); box.appendChild(ta); box.appendChild(err);
    dialog("Send " + t.id + " back", box, "Send back", function () {
      var note = ta.value.trim();
      if (note.length < 3) { err.textContent = "Say what to change (a few words is enough)."; ta.focus(); return false; }
      t.status = "todo"; t.notes = "Your note: " + note.slice(0, 200); t.at = Date.now(); log("sent back", t.id + " · dashboard"); render();
      toast(t.id + " goes back to the queue with your note.");
    });
    ta.focus();
  }

  function runNow() {
    if (S.running) return;
    var next = S.tasks.filter(function (t) { return t.status === "todo"; }).sort(function (a, b) { return (a.pri > b.pri) - (a.pri < b.pri) || a.at - b.at; })[0];
    var run = { name: "agents", how: "your button", state: "running", at: Date.now(), secs: 0 };
    S.runs.unshift(run); S.running = true; render();
    toast("Started. Watch the Runs list.");
    var steps = next ? [["model call", "gpt-oss-120b · " + next.id + " drafted"], ["model call", "gemini-3.5-flash-lite · checker: PASS"], ["task checked", next.id + " · review"]] : [];
    var i = 0, tickMs = reduced ? 600 : 1400;
    var timer = setInterval(function () {
      run.secs += 37;
      if (i < steps.length) { log(steps[i][0], steps[i][1]); S.calls += steps[i][0] === "model call" ? 1 : 0; i++; render(); return; }
      clearInterval(timer);
      run.state = "success"; S.running = false;
      if (next) {
        next.status = "review"; next.at = Date.now(); delete next.notes;
        log("notice sent", next.id + " · telegram");
        S.notice = "Telegram · Draft ready for you: " + next.id + " · " + next.title + ". [Approve] [Send back]";
      }
      S.lastOk = Date.now(); render();
      toast(next ? next.id + " is ready for you. A notice went to Telegram." : "Queue empty: nothing to do.");
    }, tickMs);
  }

  var COLS = [["review", "Waiting for you"], ["todo", "In the queue"], ["done", "Approved"], ["rejected", "Stopped"]];

  function card(t) {
    var li = el("li", "task p-" + t.pri), head = el("div", "row between");
    head.appendChild(el("b", "", t.id)); var who = el("span", "small muted", t.owner + " · "); who.appendChild(el("span", "pri", t.pri)); head.appendChild(who);
    li.appendChild(head); li.appendChild(el("p", "ttl", t.title)); li.appendChild(el("p", "small muted", ago(t.at)));
    if (t.notes) li.appendChild(el("p", "small notes", t.notes));
    var row = el("div", "row");
    if (t.status === "review" || t.status === "done") row.appendChild(btn("Read", "", function () { read(t); }, "Read " + t.id));
    if (t.status === "review") { var a = btn(t.pending ? "Approving…" : "Approve", "primary", function () { approve(t); }, "Approve " + t.id); a.disabled = !!t.pending; row.appendChild(a); }
    if (t.status === "review" || t.status === "rejected") row.appendChild(btn("Send back", "", function () { sendBack(t); }, "Send " + t.id + " back"));
    if (row.childNodes.length) li.appendChild(row);
    return li;
  }

  function render() {
    var count = function (s) { return S.tasks.filter(function (t) { return t.status === s; }).length; };
    var frag = document.createDocumentFragment();
    var top = el("div", "row between demo-top");
    var live = el("span", "live ok", S.running ? "Live · a run is working" : "Live · updated " + ago(S.lastOk));
    live.setAttribute("role", "status");
    top.appendChild(el("b", "", "Sunrise Candles · sample team"));
    top.appendChild(live);
    var run = btn(S.running ? "Running…" : "Run the team now", "primary", runNow); run.disabled = S.running;
    top.appendChild(run);
    frag.appendChild(top);
    var k = el("div", "kpis");
    [["Waiting for you", count("review")], ["In the queue", count("todo")], ["Approved", count("done")], ["Model calls today", S.calls + " / 150"], ["Cost today", "$0.00"]].forEach(function (x) {
      var d = el("div", "kpi"); d.appendChild(el("span", "kpi-n", String(x[1]))); d.appendChild(el("span", "kpi-l", x[0])); k.appendChild(d);
    });
    frag.appendChild(k);
    var board = el("div", "board");
    COLS.forEach(function (c) {
      var col = el("section", "col"), list = S.tasks.filter(function (t) { return t.status === c[0]; }).sort(function (a, b) { return b.at - a.at; });
      col.setAttribute("aria-label", c[1] + ", " + list.length);
      col.appendChild(el("h3", "", c[1] + " (" + list.length + ")"));
      var ol = el("ol", "tasks");
      list.forEach(function (t) { ol.appendChild(card(t)); });
      col.appendChild(list.length ? ol : el("p", "small muted", c[0] === "review" ? "Nothing waits for you." : "None."));
      board.appendChild(col);
    });
    frag.appendChild(board);
    var side = el("div", "side");
    var runs = el("section", "panel"); runs.appendChild(el("h3", "", "Runs"));
    var rl = el("ol", "runs");
    S.runs.slice(0, 5).forEach(function (r) {
      var li = el("li", "run " + (r.state === "running" ? "live" : r.state === "success" ? "ok" : "bad"));
      li.appendChild(el("span", "dot")); li.appendChild(el("span", "", r.name + " · " + r.how));
      li.appendChild(el("span", "small muted", [r.state === "running" ? "running" : r.state, r.retry ? "retry " + r.retry : "", r.secs ? Math.floor(r.secs / 60) + " min " + (r.secs % 60) + " s" : "", ago(r.at)].filter(Boolean).join(" · ")));
      rl.appendChild(li);
    });
    runs.appendChild(rl); side.appendChild(runs);
    var use = el("section", "panel"); use.appendChild(el("h3", "", "Free-model use today"));
    [["groq", Math.min(200, S.calls - 9), 200], ["gemini", 7, 0], ["openrouter", 2, 50]].forEach(function (u) {
      var r = el("div", "use"), bar = el("div", "bar"), fill = el("span");
      r.appendChild(el("span", "small", u[0] + ": " + u[1] + (u[2] ? " of " + u[2] + " free" : " calls")));
      fill.style.transform = "translateX(" + ((u[2] ? Math.min(100, Math.round(100 * u[1] / u[2])) : 5) - 100) + "%)";
      bar.setAttribute("role", "meter"); bar.setAttribute("aria-label", u[0] + " calls today"); bar.setAttribute("aria-valuenow", String(u[1]));
      bar.setAttribute("aria-valuemin", "0"); bar.setAttribute("aria-valuemax", String(u[2] || 100));
      bar.appendChild(fill); r.appendChild(bar); use.appendChild(r);
    });
    side.appendChild(use);
    var note = el("section", "panel"); note.appendChild(el("h3", "", "Latest notice"));
    note.appendChild(el("p", "notice small", S.notice)); side.appendChild(note);
    var au = el("section", "panel"); au.appendChild(el("h3", "", "Audit log"));
    var al = el("ol", "audit");
    S.audit.slice(-5).reverse().forEach(function (a) { var li = el("li", "small"); li.appendChild(el("b", "", a[0])); li.appendChild(document.createTextNode(" · " + a[1])); al.appendChild(li); });
    au.appendChild(al); side.appendChild(au);
    frag.appendChild(side);
    var keep = document.activeElement && root.contains(document.activeElement) ? document.activeElement.getAttribute("aria-label") || document.activeElement.textContent : null;
    root.replaceChildren(frag);
    if (keep) { var again = Array.prototype.find.call(root.querySelectorAll("button"), function (b) { return (b.getAttribute("aria-label") || b.textContent) === keep; }); if (again) again.focus(); }
  }

  render();
  setInterval(function () { if (!document.hidden && !S.running) { var n = root.querySelector(".live"); if (n) n.textContent = "Live · updated " + ago(S.lastOk); } }, 5000);
})();
