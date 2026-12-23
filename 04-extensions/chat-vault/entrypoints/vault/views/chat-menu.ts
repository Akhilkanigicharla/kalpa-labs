// A small "More" (⋯) menu button: ARIA menu-button pattern (WAI-ARIA APG). Opens with click, Enter, Space or ArrowDown;
// ArrowUp/ArrowDown/Home/End move between items, Escape or Tab closes, focus goes back to the button.
import { h, icon } from "../ui";

const DOTS = '<circle cx="5" cy="12" r="1.6"/><circle cx="12" cy="12" r="1.6"/><circle cx="19" cy="12" r="1.6"/>';
let seq = 0;

/** Turns any button (from a feature hook too) into a menu item. */
function asItem(el: HTMLElement): HTMLElement {
  el.setAttribute("role", "menuitem");
  el.tabIndex = -1;
  el.classList.remove("btn", "small", "primary");
  el.classList.add("menu-item");
  return el;
}

export function moreMenu(label: string, items: Array<HTMLElement | "sep" | null>): HTMLElement {
  const id = `menu${++seq}`;
  const btn = h("button", { class: "btn small more", type: "button", "aria-haspopup": "menu", "aria-expanded": "false", "aria-controls": id }, icon(DOTS), h("span", {}, label));
  const list = items.filter((x): x is HTMLElement | "sep" => !!x).map((x) => (x === "sep" ? h("div", { role: "separator", class: "menu-sep" }) : asItem(x)));
  const menu = h("div", { class: "menu", role: "menu", id, "aria-label": label, hidden: true }, ...list);
  const wrap = h("div", { class: "menu-wrap" }, btn, menu);
  const entries = () => list.filter((x): x is HTMLElement => x.getAttribute("role") === "menuitem" && !(x as HTMLButtonElement).disabled);
  const focusAt = (i: number) => { const e = entries(); if (e.length) e[(i + e.length) % e.length]!.focus(); };
  const close = (back = true) => {
    if (menu.hidden) return;
    menu.hidden = true; btn.setAttribute("aria-expanded", "false");
    document.removeEventListener("pointerdown", outside, true);
    if (back) btn.focus();
  };
  const outside = (e: Event) => { if (!wrap.contains(e.target as Node)) close(false); };
  const open = (at = 0) => {
    menu.hidden = false; btn.setAttribute("aria-expanded", "true");
    document.addEventListener("pointerdown", outside, true);
    focusAt(at);
  };
  btn.addEventListener("click", () => (menu.hidden ? open() : close()));
  btn.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown") { e.preventDefault(); open(0); }
    else if (e.key === "ArrowUp") { e.preventDefault(); open(-1); }
  });
  menu.addEventListener("keydown", (e) => {
    const e2 = entries();
    const i = e2.indexOf(document.activeElement as HTMLElement);
    if (e.key === "ArrowDown") { e.preventDefault(); focusAt(i + 1); }
    else if (e.key === "ArrowUp") { e.preventDefault(); focusAt(i - 1); }
    else if (e.key === "Home") { e.preventDefault(); focusAt(0); }
    else if (e.key === "End") { e.preventDefault(); focusAt(-1); }
    else if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); close(); }
    else if (e.key === "Tab") close(false);
  });
  // an item does its job, then the menu closes (after its own click handler has run)
  menu.addEventListener("click", (e) => { if ((e.target as Element).closest("[role=menuitem]")) setTimeout(() => close(menu.contains(document.activeElement))); });
  return wrap;
}
