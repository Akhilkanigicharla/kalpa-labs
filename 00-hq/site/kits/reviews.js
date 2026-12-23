// Verified buyer reviews on a shop page (22 Dec 2026). Each <section data-reviews="<family>/<item>" hidden> asks
// /reviews/api/<family>/<item> for the reviews its buyers agreed to show (every rating, low ones too) and stays hidden
// when there are none or the call fails: no placeholder text, no made-up reviews. All text goes in with textContent.
(() => {
  "use strict";
  const PAGE = 10;
  const el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
  const stars = (n) => "\u2605".repeat(n) + "\u2606".repeat(5 - n);
  const day = (d) => { const x = new Date(`${d}T00:00:00Z`); return isNaN(x) ? "" : x.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }); };

  function item(r) {
    const li = el("li", "rv-i");
    const top = el("p", "rv-top");
    const s = el("span", "rv-s", stars(r.rating)); s.setAttribute("aria-hidden", "true");
    top.append(s, el("span", "rv-sr", `Rated ${r.rating} out of 5`), el("b", "rv-n", r.name), el("span", "rv-v", r.label));
    li.append(top);
    if (r.text) li.append(el("p", "rv-t", r.text));
    const d = day(r.date);
    if (d) { const time = el("time", "rv-d", d); time.dateTime = r.date; li.append(time); }
    return li;
  }

  async function show(box) {
    const id = box.getAttribute("data-reviews") || "";
    if (!/^[a-z0-9-]{1,40}\/[a-z0-9-]{1,40}$/.test(id)) return;
    let j;
    try {
      const r = await fetch(`/reviews/api/${id}`, { credentials: "omit" });
      if (!r.ok) return;
      j = await r.json();
    } catch { return; }
    const list = Array.isArray(j && j.reviews) ? j.reviews.filter((x) => Number.isInteger(x.rating) && x.rating >= 1 && x.rating <= 5) : [];
    if (!list.length) return;   // nothing shown: a quiet nothing
    const avg = typeof j.average === "number" ? j.average.toFixed(1) : null;
    box.querySelector(".rv-sum").textContent = `${avg ? `${avg} out of 5 · ` : ""}${list.length} ${list.length === 1 ? "review" : "reviews"} from verified buyers`;
    const ul = box.querySelector(".rv-l");
    list.slice(0, PAGE).forEach((r) => ul.append(item(r)));
    if (list.length > PAGE) {
      const more = el("button", "rv-more", `Show all ${list.length} reviews`);
      more.type = "button";
      more.addEventListener("click", () => { list.slice(PAGE).forEach((r) => ul.append(item(r))); more.remove(); });
      ul.after(more);
    }
    box.hidden = false;
  }

  document.querySelectorAll("[data-reviews]").forEach(show);
})();
