# PinVeil product spec (rebuild, 23-24 Dec 2026)

Research behind every decision: `08-microapps/research/pinveil-research-2026-12-23.md` (papers, WCAG 3.3.8, NIST 800-63B-4,
ASVS 5.0, competitors, buyers). API contract: `spec/API.md`. Server internals: `spec/SERVER.md`. Standards audit:
`design/standards-audit-2026-12-23.md`.

## What a paying buyer gets
A business with a screen other people can see (kiosk, shop counter, gym or door tablet, staff login, web wallet) adds a
PIN pad whose digits never enter its page: the server draws a fresh layout for every tap, the page sends back key
positions only, and the result (`match` / `no_match` / `locked`) reaches only the business's own server. Three modes:
**Shuffle** (new layout per tap), **Earphones** (a spoken number per tap, heard only by the person typing; Bianchi et al.
TEI 2011), **Phone Veil** (labels only on the person's own phone, blank keys on the shared screen; paired by QR with a
4-digit match code). Delivered as an HTTPS API + a JS SDK (plain JS, React, Vue, Svelte, `<pin-veil-pad>` web component,
typed `.d.ts`), Node/Python/MCP kits, a WordPress plugin, and a dashboard.

## Plans (approved by Akhil 22 Dec 2026, DECISIONS.md row 22 Dec; unchanged by this rebuild)
| Plan | Price | Live PIN entries / month | Projects | Modes | Webhooks | Mark on pad |
|---|---|---|---|---|---|---|
| Free | $0 | 1,000 | 1 | Shuffle, Earphones | test keys only | small PinVeil mark |
| Starter | $19 a month, $190 a year · India ₹999 a month | 50,000 | 1 | all three | live | none |
| Pro | $49 a month, $490 a year · India ₹2,999 a month | 250,000 | 5 | all three | live | none |
Test keys: every mode and webhooks, 10,000 finished sessions a month per project, never billed. Over the limit: new live
sessions answer 402 until the 1st (no surprise bill). Nothing renews by itself: each payment buys 30 or 365 days.

## Delivery and licence check
Checkout = the shared Kalpa app checkout (`/apps/pay/<offer>/`; Razorpay in India, PayPal abroad, Dodo for EU/EEA/UK once
on). It stores a server-signed unlock in the browser; the dashboard posts it to `POST /dash/billing/redeem`, which checks it
with the checkout's own `checkUnlock` (HMAC signature, end date, refunds/disputes asked of the provider), applies it to the
signed-in account at once (no reload), and records the payment so it can upgrade one account only. A plan ends on its
`plan_until`; the account reads as Free again and keeps its projects. Offers are `on_sale:false` until Akhil's go.

## Real-time integrations
| Where | What updates live | How |
|---|---|---|
| Landing sandbox | session timeline (session made, pairing, a fresh layout per digit, each tap as a position, verify result); Phone Veil pairing badge (waiting → scanned → paired / expired) | pad `onState` events (SDK-shaped), pairing polled every 1.5 s |
| Dashboard Events | event log + webhook delivery log (attempt, HTTP answer, time taken, next retry, "Send again") | ETag polling every 5 s while visible, 304 when quiet, pause button, polite announcements |
| Dashboard Overview | usage chart and plan meter | ETag polling every 30 s while open |
| Dashboard Billing | plan starts the moment the buyer is back from checkout | unlock redeemed on load and on tab focus |
| Settings | "Send test event" shows the endpoint's answer | one signed POST, logged as a delivery |
| Status page | API, store, secret and webhook backlog checks; 30-check history; incident history | `/health` every 30 s while visible; `status/incidents.json` |
| Admin | switches, customers, errors, log | each action re-reads |
SSE/WebSockets were not used: Netlify Functions close each request, so a long-lived stream isn't available on the free
tier; ETag polling gives the same "appears within seconds" feel at the cost of a tiny 304.

## Screens and states
| Screen | Empty | Loading | Error + recovery | Success | Destructive protection |
|---|---|---|---|---|---|
| Landing + sandbox | "Nothing yet" timeline line; idle pad | busy button text, pad picture loading state | resting box + Try again (503); 429 says when; expired sandbox asks for a new test PIN | verdict card + JSON + timeline line | n/a |
| Phone page | — | "Waiting…" | used/expired code says so plainly | match code, then layout | n/a |
| Dashboard sign-in | sign-in and sign-up cards | busy buttons | passkey errors in plain words; no-passkey browser note | toast "Account made" | n/a |
| Overview | getting-set-up checklist | chart skeleton | error box with Try again | usage meter, plan card | n/a |
| Keys | "Create test keys" | busy | error box | secret shown once, copy confirmation, "I have stored it" gate | rolling or revoking live keys needs the project name typed; test keys ask once |
| Settings | no websites / no webhook | busy | inline field errors (smart validation) | Delivered / Not delivered line | remove webhook confirm; delete account needs the name typed |
| Events + deliveries | "No live events yet…" with what to do | skeleton rows | error box; 429 "slowing down" line | new rows highlighted + announced | n/a |
| Billing | Free + offers | "Checking your payment…" | billing off / used elsewhere / refunded in plain words | "Starter is on until …" + toast | n/a |
| Status | — | "Checking…" | "unknown" when unreachable | Operational / degraded / down + history | n/a |
| Admin | "No customers match" | skeleton rows | error box with Try again; 404 "admin isn't switched on" | messages per action | pause account and pause a switch need a confirm (+ reason) |
| 404 | custom page with links home | — | — | — | — |
Every control is at least 44 px; the pad is one tab stop with arrow keys; reduced motion turns off pulses and highlights;
a short haptic tick on each tap where the device supports it; Kalpa tap ripple everywhere; white Kalpa look by default with a dark option.

## Admin needs (ENG 146-147, admin-page-12)
`/pinveil/admin/` with `PINVEIL_ADMIN_TOKEN`: customers (joined, last seen, plan, status) with search; read-only view
logged first; sign-in help (one-time 30-minute link adds a passkey); refund in Razorpay/PayPal, then end the plan here;
pause/unpause; server errors with the customer; feature off switches (sessions, sandbox, sign-ups, webhooks) without a
deploy; log of every admin action written before it runs.
