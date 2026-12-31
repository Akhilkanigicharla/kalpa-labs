// CEO Room, "The plan and all 101 agents" (25 Dec 2026, Akhil: every agent with a target, working until March).
// Private targets come from the `book` dataset, live work from `agents_now` (task files and the open work list). Text only, never HTML.
(() => {
  const h = (tag, cls, ...kids) => { const e = document.createElement(tag); if (cls) e.className = cls; e.append(...kids.filter(k => k != null)); return e; };
  const css = h("style"); css.textContent = `
#now .n-five{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,9.5rem),1fr));gap:var(--cds-gap-sm)}
#now .n-five .kx-count{font-size:1.45rem}
#now details{border:1px solid var(--color-border-line);border-radius:14px;background:var(--color-panel);min-width:0}
#now summary{cursor:pointer;min-height:48px;padding:.5rem .85rem;display:flex;flex-wrap:wrap;gap:.2rem .7rem;align-items:center}
#now summary b{font-weight:600}#now summary:focus-visible{outline:2px solid var(--kx-a);outline-offset:2px;border-radius:14px}
#now .n-teams{display:grid;gap:8px}
#now .n-list{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,18rem),1fr));gap:8px;padding:0 10px 10px}
#now .n-a{border-radius:12px;background:var(--tint);padding:.6rem .7rem;display:flex;flex-direction:column;gap:.2rem;min-width:0;overflow-wrap:anywhere}
#now .n-a p{margin:0;font-size:var(--cds-font-size-caption);color:var(--color-fg-muted)}#now .n-a p b{color:var(--color-fg);font-weight:600}
#now .n-a a{color:var(--kv-leaf);display:inline-block;padding:.35rem 0}`; document.head.append(css);
  const inr = n => "₹" + Math.round(n || 0).toLocaleString("en-IN");
  const ago = iso => { const m = Math.round((Date.now() - Date.parse(iso)) / 6e4); return m < 60 ? Math.max(m, 1) + " min ago" : m < 1440 ? Math.round(m / 60) + " h ago" : Math.round(m / 1440) + " d ago"; };
  const line = (label, ...rest) => h("p", null, h("b", null, label + " "), ...rest);
  const open = new Set(); let q = "", filter = "all", shown = "", timer;

  function agent(a, w) {
    const month = { 0: "jan", 1: "feb", 2: "mar" }[new Date(Date.now() + 198e5).getUTCMonth()] || "to_31_dec", when = { jan: "January", feb: "February", mar: "March" }[month] || "31 December";
    const box = h("div", "n-a", h("b", null, a.name)); const last = w && w.last;
    box.append(line("Target:", `${a.counted}: ${a.targets[month]} by the end of ${when}`), line("Next job:", (w && w.next) || a.next_job));
    const p = line("Last finished:", last ? `${last.title}, ${ago(last.at)}. ` : "nothing yet");
    if (last && !a.private_output && /^https:\/\//.test(last.url || "")) { const l = h("a", null, "Open the proof"); l.href = last.url; l.target = "_blank"; l.rel = "noopener noreferrer"; p.append(l); }
    box.append(p); return box;
  }
  function draw() {
    const box = document.getElementById("now"), book = dash.data("book"), work = dash.data("agents_now"), num = dash.data("numbers"), plan = dash.data("book_plan"); if (!box) return;
    if (book.status !== "ok" || plan.status !== "ok") { box.replaceChildren(h("h3", null, "The plan and all 101 agents"), h("p", "kx-note", book.status === "loading" ? "Loading the plan…" : "The company book isn't loaded here yet.")); return; }
    const key = JSON.stringify([book.at, work.at, num.at, dash.data("shops").at, q, filter]); if (key === shown) return; shown = key;
    const by = Object.fromEntries((work.data || []).map(r => [r.id, r])), n = m => (num.data || []).find(r => r.metric === m) || {}, got = Number(n("received").value) || 0;
    const goal = plan.data[plan.data.length - 1], next = plan.data.find(p => Date.parse(p.by) >= Date.now()) || goal, busy = book.data.filter(a => by[a.id] && by[a.id].last).length;
    const bar = h("div", "kx-bar", h("span")); bar.firstChild.style.cssText = `transform:translateX(${Math.min(100, got / goal.target * 100) - 100}%);--c:var(--color-ok)`;
    const five = h("div", "n-five", ...[["received_week", "Money in, last 7 days", 1], ["payments_week", "Payments, last 7 days"], ["visitors_week", "Visitors, last 7 days"], ["finished_week", "Jobs finished and checked, last 7 days"]]
      .map(([m, label, money]) => { const v = n(m).value; return h("div", "kx-fact", h("div", "k", label), h("div", "kx-count", v == null || v === "" ? "Not counted yet" : money ? inr(v) : String(v))); }));
    const shop = dash.data("shops"), sold = (shop.data || []).filter(s => s.india || s.abroad), fact = h("div", "kx-fact", h("div", "k", "Products with an open pay page"), h("div", "kx-count", shop.status === "ok" ? String(sold.length) : "Not counted yet"));
    five.append(fact); const names = shop.status === "ok" && h("p", "kx-note", sold.length ? `Open pay pages: ${sold.map(s => s.name + (s.abroad ? "" : " (India only)")).join(", ")}. Seen on the live site ${new Date(shop.at).toLocaleString("en-IN", { timeZone: "Asia/Kolkata", day: "numeric", month: "short", hour: "numeric", minute: "2-digit" })}. Open means the Pay button works. It doesn't mean the product is finished.` : "No pay page takes money right now.");
    const find = h("input", "kx-search"); find.type = "search"; find.maxLength = 60; find.placeholder = "Find an agent, e.g. legal, video, tester"; find.setAttribute("aria-label", "Find an agent"); find.value = q; find.id = "now-q";
    find.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(() => { q = find.value; draw(); const f = document.getElementById("now-q"); f.focus(); f.setSelectionRange(q.length, q.length); }, 200); });
    const chips = [["all", `All ${book.data.length}`], ["none", "Nothing finished yet"], ["done", "Has finished work"]].map(([k, t]) => { const b = h("button", "kx-btn", t); b.type = "button"; b.setAttribute("aria-pressed", String(filter === k)); b.addEventListener("click", () => { filter = k; draw(); }); return b; });
    const words = q.trim().toLowerCase(), hit = a => (!words || `${a.name} ${a.team} ${a.counted} ${a.next_job}`.toLowerCase().includes(words)) && (filter === "all" || !!(by[a.id] && by[a.id].last) === (filter === "done"));
    const teams = [...new Set(book.data.map(a => a.team))].map(t => {
      const all = book.data.filter(a => a.team === t), list = all.filter(hit); if (!list.length) return null;
      const d = h("details", null, h("summary", null, h("b", null, t), h("span", "kx-sub", `${list.length} agent${list.length === 1 ? "" : "s"} · ${all.filter(a => by[a.id] && by[a.id].last).length} with finished work`)));
      const fill = () => { if (d.open && d.children.length === 1) { if (/legal/i.test(t)) d.append(h("p", "kx-note", "An AI review, never an advocate's opinion.")); d.append(h("div", "n-list", ...list.map(a => agent(a, by[a.id])))); } };
      d.addEventListener("toggle", () => { d.open ? open.add(t) : open.delete(t); fill(); }); d.open = open.has(t) || !!words; fill(); return d; });
    box.replaceChildren(h("h3", null, `The plan: ${inr(goal.target)} received by 31 March 2027`), h("p", "kx-note", `${inr(got)} has arrived so far. The step now is ${inr(next.target)} by the end of ${next.name}. Only real payments count.`), bar, five, names || null,
      h("h3", null, `All ${book.data.length} agents, one target each`), h("p", "kx-note", `${busy} have finished work that passed its check. Tap a team to see each agent's target, next job and last finished job.`),
      h("div", "kx-filter", find), h("div", "kx-filter", ...chips), teams.some(Boolean) ? h("div", "n-teams", ...teams.filter(Boolean)) : h("p", "kx-empty", "No agent matches. Clear the search or pick All."));
  }
  dash.onData(draw);
})();
