// Svelte wrapper as a plain action, so no Svelte compiler is needed:  <div use:pinveil={{ session, token, onDone }} />
// Works in Svelte 3, 4 and 5. A new session or token restarts the pad.
import { mount } from "./pad.js";

export function pinveil(node, options) {
  let opts = options || {};
  let ctl = opts.session && opts.token ? mount(node, opts) : null;
  return {
    update(next) {
      const n = next || {};
      if (n.session === opts.session && n.token === opts.token) { opts = n; return; }
      if (ctl) ctl.destroy();
      opts = n;
      ctl = n.session && n.token ? mount(node, n) : null;
    },
    destroy() { if (ctl) ctl.destroy(); ctl = null; },
  };
}

export default pinveil;
