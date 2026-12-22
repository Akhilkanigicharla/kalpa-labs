// @kalpalabs/pinveil/vue
import type { DefineComponent } from "vue";
import type { PinVeilOptions } from "./index";

type Props = Omit<PinVeilOptions, "onDone" | "onChange" | "onError" | "onRestart" | "fetch">;
/** Emits: done {session}, change {count,length}, error PinVeilError, restart {reason}. */
export declare const PinVeilPad: DefineComponent<Props>;
export default PinVeilPad;
