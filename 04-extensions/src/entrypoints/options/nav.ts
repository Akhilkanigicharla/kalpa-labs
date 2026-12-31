// Settings page groups (25 Dec 2026 review): the page had about 18 cards in one long column. Every section now sits in
// one of seven groups (Saved, Protect, Bring in and take out, Share, Tidy, Pro, Settings), and one group shows at a
// time; "Everything" shows them all. A link or address to a section (#pro, #import) opens its group. The last group
// picked is remembered on this computer. No section or feature is removed. Only reads the page; changes nothing saved.
const KEY = "tlb-group";
export function startGroups(doc: Document = document): void {
  const main = doc.querySelector<HTMLElement>("main.wrap");
  const btns = [...doc.querySelectorAll<HTMLButtonElement>(".groups [data-g]")];
  if (!main || !btns.length) return;
  const secs = [...main.querySelectorAll<HTMLElement>(":scope > section[data-group]")];
  const show = (g: string) => {
    main.dataset.g = g;
    for (const s of secs) s.classList.toggle("g-on", g === "all" || s.dataset.group === g);
    for (const b of btns) b.setAttribute("aria-pressed", String(b.dataset.g === g));
    try { localStorage.setItem(KEY, g); } catch { /* storage off: the page still works */ }
  };
  const groupOf = (hash: string): string | undefined => {
    if (/^#saved=/.test(hash)) return "saved";
    const el = hash.length > 1 ? doc.getElementById(decodeURIComponent(hash.slice(1))) : null;
    return el?.closest<HTMLElement>("section[data-group]")?.dataset.group;
  };
  const follow = (hash: string) => { const g = groupOf(hash); if (g && main.dataset.g !== "all" && g !== main.dataset.g) show(g); return !!g; };
  for (const b of btns) b.addEventListener("click", () => { show(b.dataset.g ?? "saved"); doc.querySelector(".groups")?.scrollIntoView({ block: "nearest" }); });
  doc.addEventListener("click", (e) => { const a = (e.target as Element | null)?.closest?.<HTMLAnchorElement>('a[href^="#"]'); if (a) follow(a.hash); });
  addEventListener("hashchange", () => follow(location.hash));
  let start = "saved";
  try { start = localStorage.getItem(KEY) || "saved"; } catch { /* storage off */ }
  show(btns.some((b) => b.dataset.g === start) ? start : "saved");
  follow(location.hash);
}
if (typeof document !== "undefined") startGroups();

// Passphrase fields (25 Dec review): one line each, with a Show / Hide button beside it.
export function startShow(doc: Document = document): void {
  for (const b of doc.querySelectorAll<HTMLButtonElement>(".pw-show")) b.addEventListener("click", () => {
    const i = doc.getElementById(b.dataset.pw ?? "") as HTMLInputElement | null;
    if (!i) return;
    const on = i.type === "password";
    i.type = on ? "text" : "password"; b.setAttribute("aria-pressed", String(on));
    b.textContent = on ? "Hide" : "Show"; b.setAttribute("aria-label", on ? "Hide passphrase" : "Show passphrase"); i.focus();
  });
}
if (typeof document !== "undefined") startShow();
