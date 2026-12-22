# Kalpa sales desk: leads to closed deals, with Akhil's tap on every message

```
Kalpa Leads (own websites) -> import -> CRM (encrypted) -> draft (Groq, facts from offers.json, code checks)
   -> Telegram card: Send / Skip / New draft / Won / Lost -> send (only after Send) -> follow-up +4 d, +7 d
   -> inbox: "no thanks" = opted out for good; question or yes = drafted answer card; any reply stops follow-ups
```
- CRM: `crm.json.enc` on the `crm-data` branch, Fernet-encrypted with the `CRM_KEY` secret (made by the workflow on its first
  live run via `GH_SECRETS_TOKEN`). The repo is public, so lead data is never stored in plain text.
- Limits in code: 10 emails a day, one note per organisation per 4 days, 2 follow-ups at most, opt-out line in every email,
  only products that passed the production-grade check, no prices, no urgency words, only the product's own link.
- Taps: the marketing autopilot already reads the shared cards bot; it saves `sd:` taps in its state for the desk.
- Run: Actions -> "Sales desk + Studio" -> mode `dry` (preview to Akhil only) or `live`.
- Tests: `python3 00-hq/sales/test_desk.py` (offline).

## Before the first live run (Akhil, on a laptop)
1. Gmail app password for the business mailbox -> secrets `SALES_SMTP_USER` (the address) and `SALES_SMTP_PASS`.
2. Say "go" for live; the schedule line in the workflow is then switched on.
