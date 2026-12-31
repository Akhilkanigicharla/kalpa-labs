---
name: finance-hygiene
description: Kalpa Labs finance checklist for the finance agents (FP&A, bookkeeping, billing, tax, audit). Our own, from Akhil's standards. Every figure needs a checked source.
---

# Finance hygiene (Kalpa Labs own skill)

Akhil's rule above all: **never fake a number** — every figure is either from a real record (Razorpay/PayPal payout, bank
statement, invoice) or marked as an estimate, and losers are shown too. Business advice is data with a source, not a guess.

## Checklist (with the source to check against)
- **GST:** Kalpa Labs is **not registered under GST**, so an invoice has **no GSTIN field, no tax line, and is never titled
  "tax invoice"**, and no price is shown "incl. GST". Source: our terms page ("not registered under GST, so no GST is added")
  and legal check L-note; CGST Act s.32 bars an unregistered person from collecting the tax. Say "GST No" where a form asks.
- **Invoices:** show the legal name, Udyam (UDYAM-TS-02-0382711), the invoice number and date, the item, and the exact total
  charged. No home/street address (Akhil's standing rule).
- **Reconciliation:** match every sale to a real Razorpay/PayPal payment id and the bank credit before calling it revenue;
  a refund reverses it. Source: the Razorpay dashboard payments/settlements, checked, not remembered.
- **Refunds:** the rule is **different for each product** — follow the live refund page (`00-hq/site/refunds.html`), never one
  blanket rule. For example BotBhai is a full refund within 7 days of paying; exam kits are fixed within 48 hours or refunded.
  Log the refund id.
- **Currency:** India via Razorpay (INR), abroad via PayPal; name the currency on every figure (a $ sign is ambiguous).
- **Cash forecast:** list money due in and out with dates and the opening balance; say what is an estimate.
- **Payroll/pay:** gross figures only unless a real payslip is the source; a reminder could reach someone who already paid.
- **Books:** one entry per real transaction with its source document; no entry without a document.

Keep output short and plain. If a figure cannot be sourced, say so rather than invent it.
