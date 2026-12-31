// A small stand-in for the dashboard runtime the CEO Room was written for: named datasets, calculations over them, redraw on change.
(() => {
  const raw = {}, calcs = {}, subs = []; let failed = false, first = true;
  const EMPTY = { status: "loading", data: [] };
  const data = id => {
    const c = calcs[id];
    if (c) {
      const ins = c.inputs.map(data), bad = ins.find(x => x.status !== "ok");
      if (bad) return { status: ins.some(x => x.status === "error") ? "error" : bad.status, data: [] };
      try { return { status: "ok", data: c.fn(...ins.map(x => x.data)) }; } catch (e) { console.error(id, e); return { status: "error", data: [] }; }
    }
    if (raw[id]) return { status: "ok", data: raw[id].rows, at: raw[id].at };
    return first && !failed ? EMPTY : { status: "error", data: [] };
  };
  const cell = e => { // <span data-source data-field data-where="key=value">: the first matching row's field
    const f = e.dataset.field, w = e.dataset.where; if (!f || !w || e.children.length) return;
    const d = data(e.dataset.source); if (d.status !== "ok") return;
    const [k, v] = w.split("="), r = d.data.find(x => String(x[k]) === decodeURIComponent(v)); e.textContent = r && r[f] != null && r[f] !== "" ? r[f] : "—";
  };
  const draw = () => {
    document.querySelectorAll("[data-source]").forEach(e => { e.dataset.dashSourceState = data(e.dataset.source.split(" ")[0]).status; cell(e); });
    subs.forEach(f => { try { f(); } catch (e) { console.error(e); } });
  };
  const load = async () => {
    try {
      const all = await office.get("/api/data"); failed = false;
      for (const d of all.sets) if (!raw[d.id] || raw[d.id].at !== d.at) raw[d.id] = { at: d.at, rows: Array.isArray(d.rows) ? d.rows[0] && d.rows[0].results || d.rows : d.rows };
      Object.assign(raw, window.gameCalc ? gameCalc(all.game) : {});
    } catch (e) { failed = true; }
    first = false; draw();
  };
  window.dash = { data, calc: (id, c) => { calcs[id] = c; }, loader() {}, onData: f => { subs.push(f); }, refresh: load, setLink: p => history.replaceState(null, "", "#" + p), params: () => ({}), setParams() {}, colors: [] };
  addEventListener("DOMContentLoaded", () => { load(); office.every(300000, load); });
})();
