// Compile-only usage check for the hand-written types (npm run types).
import { mount, PinVeilError, defineElement } from "./index";
import type { PinVeilState } from "./index";
import { startPhone } from "./phone";
import { usePinVeil } from "./react";
import { pinveil } from "./svelte";

const ctl = mount("#pad", {
  session: "ses_x", token: "tok", mode: "veil",
  onDone: ({ session }) => void session.toUpperCase(),
  onChange: ({ count, length }) => void (count + length),
  onError: (e: PinVeilError) => void e.code,
  refresh: async ({ reason }) => ({ session: reason, token: "t" }),
  theme: { accent: "#123456" },
  onState: (s: PinVeilState) => void (s.phase === "pairing" && s.pairing === "claimed" ? s.count : s.length),
  onAlternative: ({ phase }) => void phase.toUpperCase(),
});
const n: number = ctl.count;
ctl.destroy();
defineElement();
startPhone("#phone").stop();
const hook = usePinVeil({ session: "s", token: "t" });
const c: number = hook.count + n;
const ph: string = hook.phase + String(hook.pairing);
void ph;
pinveil(document.body, { session: "s", token: "t" }).destroy();
void c;
