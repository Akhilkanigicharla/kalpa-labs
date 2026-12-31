// A list under a text box: arrow keys, Enter, Escape or a tap. WAI-ARIA combobox with list autocomplete.
import { clear, on } from "../../ui/dom.js";

const COMBOBOX = {
  role: "combobox",
  "aria-autocomplete": "list",
  "aria-expanded": "false",
  autocomplete: "off",
  autocapitalize: "words",
  spellcheck: "false",
  enterkeyhint: "search",
};
let made = 0;

function line({ name, note }, id) {
  const li = document.createElement("li"),
    b = document.createElement("b"),
    s = document.createElement("small");
  li.id = id;
  li.setAttribute("role", "option");
  b.textContent = name;
  s.textContent = note;
  li.append(b, s);
  return li;
}
// onPick(i) when a line is chosen; onAsk() when Enter or an arrow is pressed with the list shut.
export function listbox(input, list, { onPick, onAsk }) {
  const id = list.id || `pl${++made}`;
  let at = -1;
  list.id = id;
  list.setAttribute("role", "listbox");
  for (const [k, v] of Object.entries({ ...COMBOBOX, "aria-controls": id })) input.setAttribute(k, v);
  const open = (yes) => {
    list.hidden = !yes;
    input.setAttribute("aria-expanded", String(yes));
    if (yes) return;
    at = -1;
    input.removeAttribute("aria-activedescendant");
  };
  const mark = (i) => {
    at = i;
    [...list.children].forEach((li, j) => li.setAttribute("aria-selected", String(j === i)));
    input.setAttribute("aria-activedescendant", `${id}-${i}`);
    list.children[i].scrollIntoView({ block: "nearest" });
  };
  const choose = (i) => {
    open(false);
    onPick(i);
  };
  const step = (e, by) => {
    const n = list.children.length;
    if (list.hidden || !n) return onAsk();
    e.preventDefault();
    mark((at + by + n) % n);
  };
  const press = {
    ArrowDown: (e) => step(e, 1),
    ArrowUp: (e) => step(e, -1),
    Enter(e) {
      e.preventDefault();
      if (!list.hidden && at >= 0) choose(at);
      else onAsk();
    },
    Escape(e) {
      if (list.hidden) return;
      e.preventDefault();
      e.stopPropagation();
      open(false);
    },
  };
  on(input, "keydown", (e) => Object.hasOwn(press, e.key) && press[e.key](e));
  on(input, "blur", () => setTimeout(() => open(false), 120));
  function fill(lines) {
    clear(list);
    lines.forEach((l, i) => {
      const li = line(l, `${id}-${i}`);
      on(li, "pointerdown", (e) => e.preventDefault());
      on(li, "click", () => choose(i));
      list.appendChild(li);
    });
    open(lines.length > 0);
    if (lines.length) mark(0);
  }
  return { fill, open };
}
