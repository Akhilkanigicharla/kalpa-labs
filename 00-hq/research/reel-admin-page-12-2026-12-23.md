# Reel check: "12 things to build before your first user signs up" (23 Dec 2026)

Akhil sent a Facebook reel at 07:56 IST (Mindset Affiliates). Read in a signed-out browser: caption, on-screen text and
Facebook's own video summary. No tool, repo or product is shown; it is a checklist for an owner-only admin page, with a
sample prompt ("Only my account can open it, and check that on the server, not only by hiding the link. Never show
passwords or full card numbers. Log every action I take.").

## The 12 items, checked against sources

| # | Reel item | Source check | Kalpa today |
|---|---|---|---|
| 1 | A list of every user | OWASP A01:2025 (admin data only behind server-side checks) | BotBhai admin (A132): every salon |
| 2 | The day they signed up | product practice | BotBhai: added in this change (`joined_at`) |
| 3 | The last time they logged in | OWASP Logging Cheat Sheet (log sign-ins) | missing: Supabase Auth keeps `last_sign_in_at`; not read yet (A543) |
| 4 | What plan they're on | product practice | BotBhai bills by hand, so the newest bill stands in (this change) |
| 5 | A search bar that finds anyone | product practice | BotBhai: added in this change (name search, Telugu too) |
| 6 | A read-only view of what they see | OWASP Logging Cheat Sheet (all admin actions logged) | BotBhai support view: read-only, logged first, numbers masked |
| 7 | A button that sends a password reset | normal-user test "a password reset mail" (17 Dec) | missing for BotBhai owners (A543); the site has no passwords |
| 8 | A refund button | Payments cases 10, 11 | refunds stay in the Razorpay / PayPal dashboards; the webhook then ends the unlock |
| 9 | A block button | ENG 96 | BotBhai pause; Tab Lifeboat licence revoke |
| 10 | Every error, and who hit it | OWASP A01:2025 "log access control failures, alert admins" | BotBhai `bot_errors` per salon + Telegram ops alert |
| 11 | A switch that turns a feature off | Fowler, "Feature Toggles" (ops toggles and kill switches should not need a release) | missing: today's switches are Netlify env vars that need a deploy (ENG 147, A542) |
| 12 | A log of everything you changed | OWASP Logging Cheat Sheet ("all actions by application administrators") | BotBhai `audit_log` (pause, resume, view, erase) |

Site worlds (kits, apps, Tab Lifeboat, Map Story) keep no buyer accounts by design: the payment company keeps buyer data
and `00-hq/tools/sales_ledger.mjs` lists every sale without names or emails. An admin page there would mean storing
buyer data we chose not to keep, so 146 applies to them only if they ever add sign-ins.

Sources (read 23 Dec 2026):
- OWASP Top 10 2025, A01 Broken Access Control: https://top10.owasp.org/2025/A01_2025-Broken_Access_Control/ (still #1;
  "access control is only effective when implemented in trusted server-side code"; a non-admin reaching the admin page is a flaw)
- OWASP Logging Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html (log all admin
  actions; never log passwords or card data)
- Martin Fowler, Feature Toggles: https://www.martinfowler.com/articles/feature-toggles.html (ops toggles and long-lived
  kill switches; flipping one should not need a new release)

## What changed
- Standard: ENGINEERING-CHECKS rows 146 (Owner Admin Page) and 147 (Feature Off Switch Without a Deploy); master standard rebuilt.
- BotBhai admin: joined date, newest bill (period, ₹, due/paid; void skipped), search bar; tests in `admin.test.js` and `test_admin_ui.py`.
- Open: A542 (no-deploy off switch), A543 (BotBhai admin last sign-in + sign-in help).
