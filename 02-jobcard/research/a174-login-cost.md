# A174 · JobCard web login: cost per sign-in (checked 8 Dec 2026)

**Cost line:** Twilio SMS OTP to India ≈ **$0.0832 per SMS** (verified) + DLT registration (unverified fee); WhatsApp authentication template ≈ **₹0.13–₹0.20 per OTP** (unverified: Meta's own page shows no India figure); email one-time code via Supabase **₹0 per message** on Supabase's side (sending service limits unverified). Supabase's Send SMS hook (Free plan) can send the same OTP over WhatsApp instead of SMS (verified, Supabase docs).

Today the web app (`02-jobcard/web/app.mjs`) uses phone OTP (`api.sendOtp` / `api.verifyOtp`), so the route choice changes only the sender, not the screens.

| Route | Cost per login | Status | Sources (fetched 8 Dec 2026) |
|---|---|---|---|
| SMS OTP via Twilio (Supabase built-in provider) | $0.0832 per segment + $0.001 per failed message; carrier fees may apply | **Verified** (provider page + 2nd source agree) | [Twilio India SMS pricing](https://www.twilio.com/sms/pricing/in); [sent.dm India SMS pricing](https://www.sent.dm/resources/india-sms-pricing) (same $0.0832) |
| India DLT registration needed for any SMS route | one-time ₹5,900–₹10,000 + yearly ₹2,500–₹5,000 | **Unverified** (one source only, page dated 2025) | sent.dm page above |
| WhatsApp authentication template (Meta Cloud API) via Supabase Send SMS hook | ₹0.13 (MyOperator, rates of Jul 2025) or ₹0.15–₹0.20 (Chatlivo, "verified Jul 2026") | **Unverified**: the two sources disagree and Meta's pricing page only links rate-card files | [Meta pricing](https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing); [MyOperator](https://support.myoperator.com/portal/en/kb/articles/whatsapp-has-shifted-to-per-message-pricing-effective-july-1-2025-based-on-message-categories-and-your-recipient-s-country-in-india-there-are-three-paid-categories); [Chatlivo on dev.to](https://dev.to/chatlivo/whatsapp-business-api-pricing-2026-india-rates-free-tier-21ed) |
| Meta free tier | 1,000 delivered **service** messages/month; authentication is **not** in it (free only inside a free-entry-point window) | Verified on Meta's page only (1 source) | Meta pricing above |
| Supabase Send SMS hook can use WhatsApp | "Use alternate messaging channels such as WhatsApp"; payload has `user.phone` + `sms.otp` | **Verified** (Supabase docs, 2 pages) | [Send SMS hook](https://supabase.com/docs/guides/auth/auth-hooks/send-sms-hook); [Auth hooks](https://supabase.com/docs/guides/auth/auth-hooks) (Send SMS + Send Email: "Free, Pro") |
| Email one-time code / magic link | ₹0 on Supabase; Supabase's default mailer limits and a free sender's limits not checked today | **Unverified** (Supabase SMTP page fetch was not allowed in this run) | — |

## Reading for Akhil (no pick made for him)
- Cheapest per login: email code (₹0), but mechanics/shops in Hyderabad may not check email; it also needs a sending service for real volume.
- Cheapest phone route: WhatsApp authentication template, roughly 30–40× cheaper than a Twilio SMS on the figures above, and no DLT paperwork; needs Akhil's WhatsApp Business (Meta) account + an approved authentication template. Legal: authentication templates are allowed for OTPs (WhatsApp Business policy; the user asked for the code themselves).
- SMS: most expensive and needs DLT registration in India (TRAI) before any OTP is delivered.
- Possible mix: WhatsApp code first, email code as a fallback.

Next: Akhil picks (CEO queue C126). Then build the chosen sender (Send SMS hook Edge Function or email code) with a login test.
