# Offer: AI bill savings share (b6, Ledger Peaks consulting)

_Draft by Claude, 10 Dec 2026. Status: **internal draft, nothing published or sent.** The rate (20% of 3 months) was approved by Akhil on 11 Nov 2026 for the first 3 clients (ROADMAP A215). Everything marked **[AKHIL YES]** waits on his decision; everything marked **[LAWYER CHECK]** waits on a lawyer's read before a client sees it._

## 1. The offer in one paragraph (client-facing wording)
**Pay only from savings per conversation that we can prove.** We study your AI usage export for free and show where the bill can come down. Your team makes the changes you choose. For the next 3 months (3 blocks of 30 days) we measure your bill the same way as before, per conversation or request, so more or less traffic doesn't count. If your AI cost per conversation went down, we share 20% of what you saved over those 3 months. If it didn't, you pay nothing. Your total bill can still go up if your traffic grows; the fee follows the saving per conversation, not the total bill. Every number comes from your own billing exports, and you can re-run our calculation yourself.

What we never say: a savings percentage before we have measured it, "guaranteed savings", "certified". (06-finops/CLAUDE.md: no savings percentages without our own measured data.)

## 2. Who it is for
Indian startups and SaaS teams that pay OpenAI, Anthropic, Google or similar per token, can export usage (provider export, LiteLLM, Langfuse or a CSV) and spend enough for savings to matter. PLAN.md sets the floor at about ₹50,000 a month of LLM spend. Offered to the **first 3 clients only**; after that the fixed ₹4,999 audit is the default.

## 3. How "proven saving" is measured
The method borrows the measurement-and-verification idea used in energy performance contracts (US DOE FEMP *M&V Guidelines* 5.0, Sept 2024): fix a "before" period, measure an "after" period, and adjust for things the supplier didn't cause. Our version is coded in `p1_cost_audit/savings_share.py` and tested in `tests/test_savings_share.py`.

| Step | Rule |
|---|---|
| Baseline | Billed usage on at least 28 different days, ending before the fixes go live (a gap of up to 7 days for rolling out the changes). Same export source as later (same Langfuse or the same provider export). |
| Unit | Cost **per unit of agreed business volume, per feature**: conversations, user requests or similar, written in the agreement and sent as a `units` column. API calls are a weak yardstick because our fixes change them (removing retries or caching cuts calls; a router adds calls), so without `units` the statement falls back to calls and warns that it is not ready to invoice. A feature needs at least 100 units in the baseline to count. |
| Window | 3 blocks of 30 days from the go-live date. |
| Traffic | Without-fixes cost = baseline cost per unit × this block's units. More or fewer customers never counts as saving or loss. |
| Provider price changes | Both sides compare at the prices in force in each block. If a provider changes the price of a model the client used in the baseline, the baseline is re-priced from the block the change falls in (`--price-change model=ratio@date`), so a cut on the old model never counts as our saving. A cut on a model we moved the client to does count: it is part of what the move earned. A model name that matches nothing is flagged. |
| Quality guard | If a feature's failed-call rate rises by more than 2 points in a block, that block's saving for the feature is not counted (its cost increases still are). |
| New features | A feature that starts after go-live is left out. |
| Netting | Savings and losses add up across all features and all 3 blocks. A bad block reduces the fee. Net zero or less = no fee. |
| Fee | 20% × net proven saving. Interim statements are shown monthly; one invoice after block 3. A statement is final only when the data reaches the last day of block 3 and has no warnings (short baseline, duplicate rows, skipped rows). |
| Currency and dates | The calculation runs in the bill's currency; the invoice converts at the rate written in the agreement. Dates are read as written in the exports, so the go-live date is agreed in the same time zone. |

Made-up example of the arithmetic (synthetic, from the test file, not an expected result): baseline 0.10 per unit; after the fixes volume doubled to 200 units a day and the bill per day rose from 10 to 12. Per unit it fell to 0.06. Each 30-day block: 600 without fixes − 360 billed = 240 saved; 720 over 3 blocks; fee 20% = 144.

## 4. What the market charges (checked 10 Dec 2026)
| Source | What it says | Link |
|---|---|---|
| Umbrex (consulting pricing framework) | Gainshare "typical ranges run 10–50% of verified gains"; baseline from 12–24 months of history, normalised for volume | https://umbrex.com/resources/frameworks/pricing-frameworks/gainshare-risk-share-pricing/ |
| Lightyear (telecom expense consultants) | Contingency fee "usually runs 20 to 50% of the savings", claimed over 12–24 months | https://lightyear.ai/blogs/telecom-expense-management-consultants |
| Education Business UK (procurement consultants) | "Charges of 25-50 per cent of your savings are commonplace" | https://www.educationbusinessuk.net/node/9689 |
| ProsperOps, nOps (cloud commitment tools) | Charge a share of realised savings; the percentage is not published (set per contract) | https://www.nops.io/blog/prosperops-pricing/ |

Our approved 20% for 3 months sits at the **low end of the rate and well below the usual 12–24 month duration**. That fits the goal (remove the "why trust a new consultant" doubt for the first 3 clients), but it earns little.

**[AKHIL YES] Proposed for client 4 onwards** (pick one, or keep the fixed fee only):
1. **Keep 20% for 3 months** for everyone. Simplest; lowest earnings.
2. **25% for 6 months.** Still inside every range above and shorter than the usual 12–24 months.
3. **Fixed ₹4,999 audit only** after the first 3 (today's default).

## 5. Draft agreement terms (Annex A)
**[LAWYER CHECK] on every clause.** Plain-English draft for a lawyer to turn into a short services agreement. Not legal advice.

1. **Parties and scope.** Kalpa Labs (Udyam-registered sole proprietorship, Hyderabad) reviews the client's AI usage data and recommends changes. The client decides which changes to make and makes them in its own systems. Kalpa Labs never asks for passwords or logins, only exports or read-only keys the client can revoke.
2. **Data.** The client sends usage metadata only (date, feature, model, tokens, cost, call count, status), never prompts, answers or end-user personal data. Kalpa Labs deletes the client's files within 14 days after the final statement, or earlier on request. [LAWYER CHECK: DPDP processor terms, if any personal data slips in]
3. **Baseline, volume unit and go-live.** Before any change is made, both sides sign the baseline file (name, date range, row count, file hash), the business volume unit per feature (for example conversations) and the go-live date with its time zone. The baseline cannot change later except by written agreement.
4. **Measurement.** Proven saving is worked out exactly as in section 3 of this offer, by `savings_share.py` at a named version. Either side may re-run it on the same files.
5. **Provider price changes.** Each side tells the other of any provider list-price change in the window; both are entered before the final statement.
6. **Fee.** 20% of the net proven saving over 3 blocks of 30 days. No proven saving, no fee. No other charges. **[AKHIL YES] optional fee cap**, for example the amount a client would pay for a fixed audit several times over; none is set today.
7. **Invoice and payment.** One invoice within 7 days after block 3, payable within 15 days. GST added only if Kalpa Labs is registered at the time. [CA CHECK: registration threshold and invoice format]
8. **If the client stops early or undoes a change.** The statement covers the blocks measured until then. **[AKHIL YES]** whether undoing a change on purpose to avoid the fee should be treated differently.
9. **Disputes.** First, both sides re-run the calculation together within 10 days. [LAWYER CHECK: what happens after that, governing law, courts or arbitration seat]
10. **No guarantee.** Kalpa Labs does not promise any saving. Recommendations are estimates based on the client's own data.
11. **Liability.** [LAWYER CHECK] Kalpa Labs' total liability is limited to the fees paid under this agreement.
12. **Confidentiality.** Neither side shares the other's data or this agreement's numbers. Kalpa Labs may name the client as a reference only with written permission.

## 6. How to run it
```bash
cd 06-finops/consulting
python3 p1_cost_audit/savings_share.py baseline.csv after.csv --go-live 2027-01-01 \
  --client "Client name" --currency USD --fx <agreed rate> --out statement.md
```
The statement prints the result, the method, a feature-by-block table, everything left out and why, and the fee.

## 7. Before the first client
- [LAWYER CHECK] Annex A turned into a short agreement (CEO queue C133).
- [AKHIL YES] Pick an option in section 4 for client 4 onwards, and say whether you want a fee cap (CEO queue C132).
- [CA CHECK] GST registration and invoice format.
