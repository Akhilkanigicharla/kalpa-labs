// @kalpalabs/pinveil/svelte: a Svelte action, <div use:pinveil={{ session, token, onDone }} />
import type { PinVeilOptions } from "./index";

export interface PinVeilAction {
  update(options: Partial<PinVeilOptions>): void;
  destroy(): void;
}
export declare function pinveil(node: HTMLElement, options: Partial<PinVeilOptions>): PinVeilAction;
export default pinveil;
