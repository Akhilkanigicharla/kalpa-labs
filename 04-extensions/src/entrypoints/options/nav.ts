// v2.9 review (24 Dec 2026): mark the section in view in the "On this page" list, so the long settings page
// always shows where you are (the pattern of Chrome's own settings). Only reads the page; changes nothing saved.
export function startNav(doc: Document = document): void {
  const links = [...doc.querySelectorAll<HTMLAnchorElement>('.jump a[href^="#"]')];
  const byId = new Map(links.map((a) => [a.hash.slice(1), a]));
  const mark = (id: string) => { for (const a of links) a.setAttribute("aria-current", String(a.hash.slice(1) === id)); };
  if (typeof IntersectionObserver === "undefined") return;
  const seen = new IntersectionObserver((es) => {
    const top = es.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)[0];
    const id = top && (top.target.id || top.target.querySelector("h2")?.id);
    if (id && byId.has(id)) mark(id);
  }, { rootMargin: "-10% 0px -70% 0px" });
  for (const id of byId.keys()) { const el = doc.getElementById(id); if (el) seen.observe(el.closest("section") ?? el); }
}
if (typeof document !== "undefined") startNav();
