// SearchMyAIChats product page: a small word-search demo over 8 made-up chats, so a visitor can feel "results as you type",
// "start of a word" and "small typos" before installing. It is NOT the extension's search engine (that one runs inside the
// extension on the person's own chats); the page says so next to the box. No network, no storage, no innerHTML.
(() => {
  // screenshots: stop the skeleton shimmer once each picture has arrived (cv.css .shot img)
  for (const img of document.querySelectorAll(".shot img")) {
    const done = () => img.setAttribute("data-loaded", "");
    if (img.complete && img.naturalWidth) done(); else img.addEventListener("load", done, { once: true });
  }
  const CHATS = [
    ["Claude", "Polite email asking for a refund", "Write a short, polite email asking an airline for a refund for a cancelled flight."],
    ["ChatGPT", "Python: remove duplicates from a list", "How do I remove duplicates from a list in Python but keep the order? Use dict.fromkeys."],
    ["Gemini", "Rainy weekend with kids", "Plan a relaxed rainy weekend at home for a family with two kids: a blanket fort and a puddle walk."],
    ["DeepSeek", "SQL: monthly totals", "SQL to get total sales per month from an orders table, grouped by month."],
    ["Perplexity", "Compound interest, simply", "Explain compound interest simply, with a small example of saving every month."],
    ["Grok", "Ideas for a 5-minute talk", "Three ideas for a 5-minute talk at a local meetup about phone batteries."],
    ["Copilot", "Sourdough starter, day 3", "My sourdough starter smells sour on day 3. How often should I feed it?"],
    ["ChatGPT", "Cover letter for a design job", "Help me write a cover letter for a junior product design job at a travel company."],
  ];
  const box = document.getElementById("demo-q");
  const out = document.getElementById("demo-out");
  const count = document.getElementById("demo-count");
  if (!box || !out || !count) return;

  const words = (s) => s.toLowerCase().match(/[\p{L}\p{N}]+/gu) || [];
  // one letter added, dropped or changed (Levenshtein distance 1), for words of 5 or more letters
  const near = (a, b) => {
    if (Math.abs(a.length - b.length) > 1) return false;
    let i = 0, j = 0, edits = 0;
    while (i < a.length && j < b.length) {
      if (a[i] === b[j]) { i++; j++; continue; }
      if (++edits > 1) return false;
      if (a.length > b.length) i++; else if (b.length > a.length) j++; else { i++; j++; }
    }
    return edits + (a.length - i) + (b.length - j) <= 1;
  };
  const hits = (q, w) => w === q || (q.length >= 2 && w.startsWith(q)) || (q.length >= 5 && near(q, w));

  function marked(text, qs) {
    const p = document.createElement("span");
    for (const part of text.split(/([\p{L}\p{N}]+)/u)) {
      if (part && qs.some((q) => hits(q, part.toLowerCase()))) {
        const m = document.createElement("mark");
        m.textContent = part;
        p.append(m);
      } else p.append(part);
    }
    return p;
  }

  function render() {
    const qs = words(box.value);
    out.replaceChildren();
    if (!qs.length) { count.textContent = "Type to search 8 sample chats."; return; }
    const found = CHATS.filter(([, t, x]) => { const ws = words(`${t} ${x}`); return qs.every((q) => ws.some((w) => hits(q, w))); });
    count.textContent = found.length === 1 ? "1 sample chat" : `${found.length} sample chats`;
    if (!found.length) {
      const empty = document.createElement("li");
      empty.className = "demo-empty";
      empty.textContent = `No sample chat matches \u201c${box.value.trim()}\u201d. Try refund, pyton or sourdough.`;
      out.append(empty);
      return;
    }
    for (const [site, title, text] of found) {
      const li = document.createElement("li");
      const tag = document.createElement("span");
      tag.className = "demo-site";
      tag.textContent = site;
      const h = document.createElement("b");
      h.append(marked(title, qs));
      const p = document.createElement("span");
      p.className = "demo-text";
      p.append(marked(text, qs));
      li.append(tag, h, p);
      out.append(li);
    }
  }
  box.addEventListener("input", render);
  for (const b of document.querySelectorAll("[data-try]")) {
    b.addEventListener("click", () => { box.value = b.getAttribute("data-try") || ""; render(); box.focus(); });
  }
  render();
})();
