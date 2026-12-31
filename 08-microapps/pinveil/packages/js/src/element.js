// <pin-veil-pad> custom element. Attributes: session, token, api-base, mode, pair-url, left-hand, large-keys,
// haptics, sound, lang, alternative (shows "Use another way" and fires pinveil-alternative). Set `refresh`, `labels` and `theme` as properties. Events (no digits, no result):
// pinveil-done {session}, pinveil-change {count,length}, pinveil-state {phase,mode,pairing,count,length}, pinveil-error {code,message,status}, pinveil-restart {reason}.
import { mount } from "./pad.js";

const ATTRS = ["session", "token", "api-base", "mode", "pair-url", "left-hand", "large-keys", "haptics", "sound", "lang", "alternative"];

export function defineElement(name = "pin-veil-pad") {
  if (typeof customElements === "undefined" || typeof HTMLElement === "undefined") return null;
  const existing = customElements.get(name);
  if (existing) return existing;
  class PinVeilPad extends HTMLElement {
    static get observedAttributes() { return ATTRS; }
    connectedCallback() { this._queue(); }
    disconnectedCallback() { if (this._ctl) { this._ctl.destroy(); this._ctl = null; } }
    attributeChangedCallback(n, a, b) { if (a !== b && this.isConnected && (n === "session" || n === "token")) this._queue(); }
    set refresh(fn) { this._refresh = fn; }
    get refresh() { return this._refresh; }
    set labels(v) { this._labels = v; }
    set theme(v) { this._theme = v; }
    get controller() { return this._ctl; }
    _queue() { if (!this._pending) { this._pending = true; queueMicrotask(() => { this._pending = false; this._start(); }); } }
    _start() {
      if (!this.isConnected) return;
      const s = this.getAttribute("session"), t = this.getAttribute("token");
      if (!s || !t) return;
      if (this._ctl) this._ctl.destroy();
      const flag = (a) => this.hasAttribute(a) && this.getAttribute(a) !== "false";
      const fire = (type, detail) => this.dispatchEvent(new CustomEvent(type, { detail, bubbles: true, composed: true }));
      try {
        this._ctl = mount(this, {
          session: s, token: t,
          apiBase: this.getAttribute("api-base") || undefined,
          mode: this.getAttribute("mode") || undefined,
          pairUrl: this.getAttribute("pair-url") || undefined,
          lang: this.getAttribute("lang") || undefined,
          leftHand: flag("left-hand"), largeKeys: flag("large-keys"), haptics: flag("haptics"), sound: flag("sound"),
          labels: this._labels, theme: this._theme, refresh: this._refresh,
          onDone: (d) => fire("pinveil-done", d),
          onChange: (d) => fire("pinveil-change", d),
          onRestart: (d) => fire("pinveil-restart", d),
          onState: (d) => fire("pinveil-state", d),
          onAlternative: flag("alternative") ? (d) => fire("pinveil-alternative", d) : undefined,
          onError: (e) => fire("pinveil-error", { code: e.code, message: e.message, status: e.status }),
        });
      } catch (e) { fire("pinveil-error", { code: e.code || "error", message: e.message, status: e.status || 0 }); }
    }
  }
  customElements.define(name, PinVeilPad);
  return PinVeilPad;
}
