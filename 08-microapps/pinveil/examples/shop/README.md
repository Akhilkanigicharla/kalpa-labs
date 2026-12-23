# Sample: store-credit kiosk with PinVeil

A small, complete integration a developer would write: a kiosk page asks for a customer number and opens the PinVeil
pad; the shop's own server starts the PIN session with its secret key and, when the pad says "finished", asks PinVeil
for the result and decides. The page never learns the PIN or the result from PinVeil.

| File | What | Lines (code, no comments or blanks) |
|---|---|---|
| `server.mjs` | Merchant backend, plain Node `http`, no framework: `POST /start`, `POST /finish`, optional `POST /webhook`, serves the page | 51 |
| `public/index.html` | Kiosk page: customer number, three "how to type" buttons, one `<script>` tag for the SDK (noindex: it's a sample) | 27 |
| `public/kiosk.js` | Opens the pad, posts the session id to `/finish`, shows the shop's answer | 24 |
| `public/kiosk.css` | Optional looks | 7 |

**109 lines in all, of which 20 touch PinVeil** (counted 22 Dec 2026): in `server.mjs` the import, `new PinVeil(...)`,
`sessions.create` and remembering which customer it is for (2), the locked-PIN message (1), `verify` and the decision
(3), the webhook check (2); in the page the `<script src>` tag (1) and the `PinVeil.mount(...)` call with `onDone` (9).
The rest is an ordinary web page and HTTP server. That is the "under 10 minutes" proof: copy the 20 lines, change the
names, done.

## Steps (about 10 minutes)

1. Sign in to the PinVeil dashboard with a passkey, make a project, press **Create test keys** and copy the secret key
   (`pv_secret_test_…`, shown once). Test keys allow `http://localhost` on any port.
2. Put the key in your server's environment, never in the page: `PINVEIL_SECRET_KEY=pv_secret_test_…`.
3. When a customer chooses a PIN, send it once from your server: `pv.accounts.set("cust_42", "4821")`.
4. Server, `POST /start`: `pv.sessions.create({ user, mode })` and return `session`, `token` (and `pair_url` for Phone
   Veil) to the page. Remember which customer the session is for.
5. Page: load `pinveil.min.js` with a `<script>` tag and call `PinVeil.mount("#pad", { session, token, pairUrl, onDone })`.
6. Page, `onDone`: send only the session id to your server. `onDone` carries no result on purpose.
7. Server, `POST /finish`: `pv.verify(session)`; approve only if `result === "match"` and `user` is the customer you
   remembered. `verify` answers once per session, so a copied answer can't be replayed.
8. Show your own message: approved, wrong PIN, or the wait (`retry_after_s`) after too many tries.
9. Optional: add a webhook in the dashboard and check its `PinVeil-Signature` with `verifyWebhook` (step shown in
   `server.mjs`).
10. Before real customers: live keys, and add your kiosk's `https://` origin under **Allowed websites**.

## Run it locally (no account, no internet)

```
cd 00-hq/site && npm ci --ignore-scripts && cd ../..
node 08-microapps/pinveil/dev/server.mjs
```
Open http://localhost:4100/ and type customer `cust_42`, PIN `4821`. The dev server runs the real PinVeil API handler
with an in-memory store and a fake server secret, so nothing is deployed and nothing leaves your machine. Phone Veil:
open the QR's link on a second browser window or phone on the same machine.

The end-to-end test `test/e2e.browser.js` drives this kiosk in Chromium on a desktop and a phone screen, with video.
