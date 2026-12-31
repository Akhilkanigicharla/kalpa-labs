// React wrapper: <PinVeilPad session token onDone … /> and usePinVeil(). React is a peer dependency.
// The pad lives in its own shadow root, so React never renders (or diffs) the keys.
import { createElement, useEffect, useRef, useState, useCallback } from "react";
import { mount } from "./pad.js";

const KEYS = ["session", "token", "apiBase", "mode", "pairUrl", "leftHand", "largeKeys", "haptics", "sound", "lang"];

function useMount(options, setState) {
  const latest = useRef(options);
  latest.current = options;
  const [node, setNode] = useState(null);
  const ctl = useRef(null);
  const deps = KEYS.map((k) => options[k]);
  useEffect(() => {
    if (!node || !options.session || !options.token) return undefined;
    const call = (name) => (d) => {
      if (setState) setState(name, d);
      const fn = latest.current["on" + name];
      if (typeof fn === "function") fn(d);
    };
    try {
      ctl.current = mount(node, Object.assign({}, options, {
        labels: latest.current.labels, theme: latest.current.theme,
        refresh: latest.current.refresh ? (x) => latest.current.refresh(x) : undefined,
        onDone: call("Done"), onChange: call("Change"), onError: call("Error"), onRestart: call("Restart"), onState: call("State"),
        onAlternative: options.onAlternative ? call("Alternative") : undefined,
      }));
    } catch (e) { call("Error")(e); }
    return () => { if (ctl.current) ctl.current.destroy(); ctl.current = null; };
  }, [node].concat(deps)); // eslint-disable-line react-hooks/exhaustive-deps
  return { ref: setNode, ctl };
}

export function PinVeilPad(props) {
  const { className, style, id } = props;
  const { ref } = useMount(props);
  return createElement("div", { ref, className, style, id, "data-pinveil": "" });
}

export function usePinVeil(options) {
  const [state, set] = useState({ count: 0, length: 0, done: false, error: null, phase: "loading", pairing: null });
  const onState = useCallback((name, d) => {
    if (name === "Change") set((s) => Object.assign({}, s, { count: d.count, length: d.length }));
    else if (name === "Done") set((s) => Object.assign({}, s, { done: true }));
    else if (name === "Error") set((s) => Object.assign({}, s, { error: d }));
    else if (name === "State") set((s) => Object.assign({}, s, { phase: d.phase, pairing: d.pairing }));
    else if (name === "Restart") set((s) => Object.assign({}, s, { count: 0, done: false, error: null }));
  }, []);
  const { ref, ctl } = useMount(options || {}, onState);
  const restart = useCallback(() => { if (ctl.current) ctl.current.restart(); }, [ctl]);
  return Object.assign({ ref, restart }, state);
}
