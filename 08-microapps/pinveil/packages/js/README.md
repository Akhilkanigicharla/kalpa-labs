# @kalpalabs/pinveil (browser SDK)

A PIN pad your page can't read. The keys are a picture that changes after every tap, the buttons are
transparent and named only by position, and the page only ever learns "finished". Your server checks the
result with `POST /verify`. Contract: `../../spec/API.md`.

## Quickstart (5 lines)
```html
<div id="pad"></div>
<script src="https://YOUR-CDN/pinveil.min.js"></script>
<script>
  PinVeil.mount("#pad", { session, token, onDone: ({ session }) => fetch("/pin/check", { method: "POST", body: session }) });
</script>
```
`session` and `token` come from your server (`POST /sessions` with your secret key). `onDone` carries no
result: your server calls `POST /verify` and decides. Never put a `pv_secret_` key in the browser (mount refuses it).

## Install
Not published to npm yet. Build it here: `npm ci && npm run build` gives `dist/pinveil.min.js` (global
`PinVeil`, registers `<pin-veil-pad>`), `dist/pinveil-phone.min.js` (the Phone Veil phone page) and ESM in
`dist/esm/` with subpaths `@kalpalabs/pinveil/react`, `/vue`, `/svelte`, `/phone`.

## Modes (the session decides)
- `shuffle`: new layout picture after every tap.
- `shift` (Earphone Shift): after the person presses "My earphones are in", the pad speaks "add k" (never a
  digit of the PIN); they tap the last figure of digit + k. "Say it again" repeats it.
- `veil` (Phone Veil): the big screen shows a QR code (from `pair_url`), then a 4-digit match code drawn as a
  picture with **They match / They don't match**; the keys go blank and the person's phone shows the labels.

## Options
`session`, `token` (required) · `apiBase` (default `https://kalpalabs.dpdns.org/pinveil/api/v1`, https only,
http only for localhost) · `pairUrl` (veil) · `refresh({reason})` → `{session, token, pairUrl?}` from your server
(used after a 30 s idle clear, expiry (410), Clear, Back, or a lost tap) · `onDone`, `onChange({count,length})`,
`onError(PinVeilError)`, `onRestart({reason})` · `theme` (`accent`, `fg`, `padBg`, `keyBg`, `radius`, … become
`--pv-*`) · `labels` (no digits allowed) · `haptics`, `sound` (one identical buzz/tone, off by default) ·
`leftHand`, `largeKeys` · `lang` (speech language) · `styleNonce` (CSP).

## Frameworks
```js
import { PinVeilPad, usePinVeil } from "@kalpalabs/pinveil/react";   // <PinVeilPad session token onDone />
import { PinVeilPad } from "@kalpalabs/pinveil/vue";                // <PinVeilPad :session :token @done />
import { pinveil } from "@kalpalabs/pinveil/svelte";                // <div use:pinveil={{ session, token, onDone }} />
```
See `examples/PinPad.svelte`. Custom element: `<pin-veil-pad session="…" token="…">` fires `pinveil-done`,
`pinveil-change`, `pinveil-error`, `pinveil-restart`.

## Phone page (veil)
Host a page at your `pair_url` path that loads `pinveil-phone.min.js` and calls
`PinVeilPhone.startPhone("#app")`. It reads `#s=&p=` once, wipes it from the address bar, pairs (single use),
shows the shop name and match code, then each layout.

## What it does not do
It does not stop someone who can see the person's own phone screen (veil) or hear their earphones (shift).
The browser never knows whether the PIN was right: only your server does.

## Accessibility
Keys are named by position ("Top row, left"), progress is spoken as words ("two of four entered"), arrow
keys move between keys, reduced motion is respected, 60 px keys (84 px with `largeKeys`), left-hand layout.

## Develop
`npm ci && npm test` (build, size budget under 20 KB gzipped, type check, jsdom tests against
`../testing/fake-api.mjs`). Licence: UNLICENSED (Kalpa Labs, all rights reserved); see THIRD_PARTY_NOTICES.md.
