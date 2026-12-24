// Tiny DOM helpers. Text always goes in with textContent; markup only comes from <template> elements in the page, never from
// strings (no innerHTML anywhere in the studio: XSS row 31, CSP style-src 'self').

export const $ = (id) => document.getElementById(id);
export const on = (el, ev, fn, opts) => { el.addEventListener(ev, fn, opts); return el; };
export const text = (el, s) => { el.textContent = s == null ? "" : String(s); return el; };
export const clone = (id) => $(id).content.firstElementChild.cloneNode(true);
export const clear = (el) => { while (el.firstChild) el.removeChild(el.firstChild); return el; };
export const show = (el, yes = true) => { el.hidden = !yes; return el; };

export function option(value, label) {
  const o = document.createElement("option");
  o.value = value;
  o.textContent = label;
  return o;
}

// Short messages at the bottom; an optional action (Undo) keeps the toast up longer. Reduced motion is handled in CSS.
export function toast(msg, { action, onAction, ms } = {}) {
  const box = $("ms-toasts"), t = document.createElement("div");
  t.className = "toast";
  t.setAttribute("role", "status");
  const span = document.createElement("span");
  span.textContent = msg;
  t.appendChild(span);
  let timer;
  const close = () => { clearTimeout(timer); t.remove(); };
  if (action) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = action;
    b.addEventListener("click", () => { close(); onAction && onAction(); });
    t.appendChild(b);
  }
  while (box.children.length >= 3) box.firstElementChild.remove();
  box.appendChild(t);
  timer = setTimeout(close, ms || (action ? 7000 : 3500));
  return close;
}

// Seconds -> "0:23".
export const clock = (s) => { const v = Math.max(0, Math.floor(s + 1e-6)); return `${Math.floor(v / 60)}:${String(v % 60).padStart(2, "0")}`; };

// "edited 3 min ago" for the stories list.
export function ago(ts, now = Date.now()) {
  const m = Math.round((now - ts) / 60000);
  if (!ts) return "not saved";
  if (m < 1) return "edited just now";
  if (m < 60) return `edited ${m} min ago`;
  const h = Math.round(m / 60);
  if (h < 24) return `edited ${h} h ago`;
  return `edited ${new Date(ts).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" })}`;
}

export const isTyping = (el) => !!el && (el.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName)) && !(el.tagName === "INPUT" && /^(range|checkbox|radio|button)$/.test(el.type));
