// Vue 3 wrapper: <PinVeilPad :session :token @done @change @error @restart />. Vue is a peer dependency.
import { defineComponent, h, ref, onMounted, onBeforeUnmount, watch } from "vue";
import { mount } from "./pad.js";

export const PinVeilPad = defineComponent({
  name: "PinVeilPad",
  props: {
    session: { type: String, required: true },
    token: { type: String, required: true },
    apiBase: String, mode: String, pairUrl: String, lang: String,
    leftHand: Boolean, largeKeys: Boolean, haptics: Boolean, sound: Boolean,
    labels: Object, theme: Object, refresh: Function,
  },
  emits: ["done", "change", "error", "restart"],
  setup(props, { emit }) {
    const el = ref(null);
    let ctl = null;
    const start = () => {
      if (ctl) { ctl.destroy(); ctl = null; }
      if (!el.value || !props.session || !props.token) return;
      try {
        ctl = mount(el.value, {
          session: props.session, token: props.token, apiBase: props.apiBase, mode: props.mode, pairUrl: props.pairUrl, lang: props.lang,
          leftHand: props.leftHand, largeKeys: props.largeKeys, haptics: props.haptics, sound: props.sound,
          labels: props.labels, theme: props.theme, refresh: props.refresh,
          onDone: (d) => emit("done", d), onChange: (d) => emit("change", d), onError: (e) => emit("error", e), onRestart: (d) => emit("restart", d),
        });
      } catch (e) { emit("error", e); }
    };
    onMounted(start);
    watch(() => [props.session, props.token, props.apiBase, props.mode, props.leftHand, props.largeKeys], start);
    onBeforeUnmount(() => { if (ctl) ctl.destroy(); ctl = null; });
    return () => h("div", { ref: el, "data-pinveil": "" });
  },
});

export default PinVeilPad;
