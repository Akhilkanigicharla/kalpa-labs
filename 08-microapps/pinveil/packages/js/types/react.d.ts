// @kalpalabs/pinveil/react
import type { CSSProperties, ReactElement } from "react";
import type { PinVeilOptions, PinVeilError, PinVeilPhase, PinVeilPairing } from "./index";

export interface PinVeilPadProps extends PinVeilOptions {
  className?: string;
  style?: CSSProperties;
  id?: string;
}
export declare function PinVeilPad(props: PinVeilPadProps): ReactElement;

export interface UsePinVeil {
  /** Put on the element that should hold the pad: <div ref={pad.ref} /> */
  ref: (node: HTMLElement | null) => void;
  count: number;
  length: number;
  /** All digits were sent. Not a result: ask your server. */
  done: boolean;
  error: PinVeilError | null;
  /** Live phase and Phone Veil pairing state, from onState. */
  phase: PinVeilPhase;
  pairing: PinVeilPairing;
  restart(): void;
}
export declare function usePinVeil(options: Partial<PinVeilOptions>): UsePinVeil;
