# Selling small digital products worldwide from India: legal and tax checklist

Prepared 22 Dec 2026, from official sources read on that date. It is research only, not legal or tax advice from a registered advocate or chartered accountant. Each point has at least two sources, and at least one of them is primary. "Unverified" means I could not confirm the point on a primary page.
Who this covers: a one-person Indian seller (Udyam, not GST-registered, turnover well under ₹20 lakh) selling PDFs, study kits, Chrome extension subscriptions and licences, a skill file, custom videos and web-app unlocks to consumers. Payments come through Razorpay and through PayPal, used directly (PayPal is not a merchant of record here).

Fetch dates: every page was read on 22 Dec 2026. Where a page showed its own date, it is given as "page:".

---

## 1. Right of withdrawal (EU and UK)

### 1a. EU: digital content not supplied on a tangible medium (PDFs, kits, the skill file, licence keys)
- [ ] **Rule.** EU consumers get 14 days to withdraw. For digital content not on a tangible medium, the 14 days start on the day the contract is concluded (CRD Art 9(1) and 9(2)(c)). The right is lost once performance has begun, but only if all of the following are true (Art 16(m), as amended by Dir 2019/2161):
  - the consumer gave prior express consent to start during the withdrawal period;
  - the consumer acknowledged that they lose the right;
  - the trader sent confirmation under Art 7(2) or Art 8(7).

  If any of these is missing and the consumer withdraws, they pay nothing (Art 14(4)(b)).
- [ ] **What the checkout must do:**
  1. Before payment, show an unticked checkbox, or require a separate positive action, worded: "I expressly consent to Kalpa Labs supplying the digital content immediately, before the 14-day withdrawal period ends, and I acknowledge that I lose my right of withdrawal once the download or access begins." A pre-ticked box will not do. The UK guidance in 1c says the same.
  2. Do not deliver until the consent is given.
  3. Within a reasonable time, and before or at delivery, send a confirmation email (a durable medium, Art 8(7)). It must contain the contract details and an explicit line confirming the consent and acknowledgement given at checkout. Store a timestamp of the consent.
  4. If a buyer skips the consent, keep the 14-day right and refund on request.
- **Sources:**
  - Directive 2011/83/EU, consolidated 28 May 2022, Arts 8(7), 9, 14(4)(b) and 16(m). EUR-Lex: https://eur-lex.europa.eu/eli/dir/2011/83/2022-05-28 (primary).
  - legislation.gov.uk copy of Dir 2011/83 Art 16: https://www.legislation.gov.uk/eudr/2011/83/article/16 (secondary copy).

### 1b. EU: services and subscriptions (extension subscriptions, custom videos, web-app access)
- [ ] **Rule.** A service contract also carries 14 days, starting from conclusion. If the consumer expressly asks for performance to start inside the period and then withdraws, they owe an amount in proportion to what has already been provided (Art 14(3)). The right is lost only once the service has been *fully performed*, and only if two things were true: performance began with prior express consent, and the consumer acknowledged losing the right on full performance (Art 16(a)).
  - Since the 2019/2161 amendments, a "digital service" is defined by reference to Dir 2019/770 (Art 2(16)).
  - A continuing SaaS-style subscription is never "fully performed" in its first 14 days. In practice that means a pro-rata refund if the consumer withdraws in that window.
- [ ] **What the checkout must do:**
  - Show a request box: "I request that the service starts immediately. I understand that if I withdraw within 14 days I will pay for the part already provided, and I lose my right of withdrawal once the service has been fully performed."
  - For a custom video, that loss happens once the video is delivered.
  - Set the subscription refund rule to pro-rata by day for the first 14 days.
- **Sources:**
  - Dir 2011/83/EU consolidated, Arts 14(3) and 16(a). EUR-Lex: https://eur-lex.europa.eu/eli/dir/2011/83/2022-05-28 (primary).
  - legislation.gov.uk copy of Art 16: https://www.legislation.gov.uk/eudr/2011/83/article/16.

### 1c. EU "withdrawal button" (Art 11a, inserted by Dir 2023/2673), in force from 19 June 2026
- [ ] **Rule.** For any distance contract concluded through a website or app, the trader must provide an online withdrawal function. It works like this:
  - It is labelled "withdraw from contract here" or an unambiguous equivalent.
  - It is prominent and stays available for the whole withdrawal period.
  - It lets the consumer give or confirm their name, the contract details and the email for the confirmation.
  - The consumer submits through a second button labelled "confirm withdrawal".
  - The trader then sends, without undue delay, an acknowledgement on a durable medium with the content of the withdrawal and the date and time it was made.
  - It applies to non-EU traders selling to EU consumers (ECC-Net).
  - Where an Art 16 exception has removed the right (for example after a valid 16(m) waiver), commentators say no button is needed. That point is unverified on a primary page.
- [ ] **What the site must do:**
  - Put a "Withdraw from contract here" link in the account area or the order email. It opens a short form with name, order ID and email, then a "Confirm withdrawal" button.
  - Send an automatic acknowledgement email showing the timestamp.
  - Keep the link live for 14 days for subscriptions, and for any digital purchase where the waiver was not given.
  - Some member states set their own wording, for example Italy's "recedi dal contratto qui" (iubenda). Check the wording for each market you localise into.
- **Sources:**
  - Dir (EU) 2023/2673, Art 11a text. EUR-Lex: https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32023L2673 (primary). I could not read the application-date article on that page.
  - ECC-Net (the EU-funded European Consumer Centres Network), "New law makes it easier to cancel online purchases" (page: 31 May 2026; says from 19 June and covers non-EU businesses): https://www.eccnet.eu/news/new-law-makes-it-easier-cancel-online-purchases
  - iubenda (page: 18 Jun 2026): https://www.iubenda.com/en/blog/online-withdrawal-function-eu-directive-2023-2673/

### 1d. UK: Consumer Contracts Regulations 2013 (CCRs)
- [ ] **Rule.** Cancellation runs for 14 days from the day the contract is entered into, for services and for digital content (reg 30).
  - **Digital content (reg 37).** The trader must not start supply before the period ends unless the consumer gives express consent and acknowledges losing the right. Once supply begins on that basis, the right to cancel ends. If the consumer gave no consent, gave no acknowledgement, or no confirmation was sent under reg 16(3), they bear no cost.
  - **Services (reg 36).** Supply needs an express request. The consumer pays a proportionate amount if they cancel, and loses the right on full performance only if they acknowledged that beforehand.
  - **Confirmation (reg 16(3)).** The confirmation must include the consent and the acknowledgement.
- [ ] **What the checkout must do:** use the same consent box and confirmation email as 1a and 1b. They satisfy both the EU and the UK rules.
- **Sources (both primary):**
  - legislation.gov.uk, SI 2013/3134 reg 37 (revised text current to 21 Dec 2026): https://www.legislation.gov.uk/uksi/2013/3134/regulation/37
  - Part 3 (regs 29, 30 and 36): https://www.legislation.gov.uk/uksi/2013/3134/part/3
  - Part 2 (regs 12(5) and 16(3)): https://www.legislation.gov.uk/uksi/2013/3134/part/2

### 1e. UK: DMCC Act 2024 subscription contracts regime. Starts 1 January 2027, so not yet in force on 22 Dec 2026
- [ ] **Rule.** Chapter 2 of Part 4 of the DMCC Act, with Schedules 22 and 23, comes into force on **1 Jan 2027** (Commencement No. 4 Regs 2026, SI 2026/1365, made 15 Dec 2026). The government had earlier said "spring 2027". The commencement regulations settle the date at 1 Jan 2027. The rules apply to contracts entered into on or after that date. For a weekly or monthly extension plan they require:
  - **Key information before the consumer commits.** It must be shown in the purchase flow, not behind a link. The final step must carry an express "obliged to pay" acknowledgement.
  - **Written confirmation.** Full pre-contract information on a durable medium before supply starts.
  - **Reminder notices.** About every 6 months for rolling monthly plans, and before the first paid renewal after a trial. They must be sent by email or SMS. A push notification is not enough.
  - **Easy online exit.** A button or simple web form, not just an email address. End-of-contract confirmation goes out within 24 hours.
  - **Cooling-off.** A 14-day initial period, plus 14-day renewal periods after a trial converts or after a renewal of 12 months or more. The digital-content waiver works only for the *initial* period, with consent and acknowledgement given by positive action and confirmed in writing before supply. A pro-rata refund applies in renewal cooling-off.
  - **Refunds.** Within 14 days, to the original payment method.
  - Whether the regime reaches non-UK traders is not stated in the part of the guidance I read. **Unverified**, but assume yes, because the products are directed at UK consumers.
- [ ] **What the site must do (before UK subscription sales on or after 1 Jan 2027):**
  - a key-facts box at checkout;
  - a "Subscribe and pay" button;
  - a confirmation email;
  - a 6-monthly reminder email job;
  - a "Cancel subscription" button in the extension or account page;
  - an automatic end-of-contract email.
- **Sources:**
  - SI 2026/1365 (primary): https://www.legislation.gov.uk/uksi/2026/1365/made
  - DBT "Guidance on the subscription contracts rules" (Dec 2026, primary): https://assets.publishing.service.gov.uk/media/6acf97da2de3184ccf8b814e/subscription-contracts-rules-guidance.pdf
  - Gov response (page: 2 Apr 2026, "spring 2027"): https://www.gov.uk/government/consultations/consultation-on-the-implementation-of-the-new-subscription-contracts-regime/outcome/government-response-to-consultation-on-the-implementation-of-the-new-subscription-contracts-regime-web-accessible-version
  - Latham & Watkins (page: 14 Sep 2026, "January 2027"): https://www.lw.com/en/insights/new-requirements-accelerated-for-uk-consumer-subscription-contracts

---

## 2. Choosing Indian law in the website terms
- [ ] **Rule.** Under Rome I Art 6(1), a contract with a consumer is governed by the law of the consumer's habitual residence where the trader *directs* activities to that country. Selling in EUR or GBP, in local languages and to "worldwide" buyers counts as directing.
  - Art 6(2): you may still choose Indian law, but the choice cannot deprive the consumer of the mandatory protections of their home law.
  - The UK kept the same Article 6 after Brexit.
  - The CJEU in C-191/15 *VKI v Amazon* (2016) held that a choice-of-law term is unfair if it misleads the consumer into thinking only the chosen law applies. Bird & Bird's reading is that the Court did not prescribe wording. The Advocate General said a general caveat should suffice.
  - The primary judgment on curia.europa.eu was not fetched. Its holding is **unverified on a primary page**.
- [ ] **Clause wording to use:**
  > "These terms are governed by the laws of India. If you are a consumer, you will also benefit from any mandatory provisions of the law of the country in which you are resident, and nothing in these terms, including this clause, affects your rights as a consumer to rely on those mandatory provisions. If you are a consumer you may also bring proceedings in the courts of your country of residence."

  The last sentence reflects consumer jurisdiction rules. Brussels I bis Arts 17–18 were **not verified** in this research.
- **Sources:**
  - Rome I, Reg (EC) 593/2008 Art 6. EUR-Lex: https://eur-lex.europa.eu/eli/reg/2008/593/eng (primary).
  - UK retained Art 6. legislation.gov.uk (metadata modified 17 Mar 2025): https://www.legislation.gov.uk/eur/2008/593/article/6 (primary, UK).
  - Bird & Bird on VKI v Amazon (2016, suggested caveat wording): https://twobirds.com/en/insights/2016/uk/the-enforceability-of-governing-law-clauses-in-cross-border-b2c-contracts

---

## 3. GDPR and UK GDPR

### 3a. Does the GDPR reach an Indian seller?
- [ ] **Rule.** Yes, if you *offer goods or services* to people in the EU (Art 3(2)(a)).
  - Under Recital 23, a website that can merely be reached from the EU is not enough.
  - These do show targeting: an EU language or currency with the option to order in it, or mentioning EU customers.
  - The EDPB adds further factors: paid ads aimed at EU users, an EU-style domain, delivery to the EU, and an international clientele.
  - A global storefront priced in EUR or GBP will be in scope of both the EU GDPR and the UK GDPR.
- **Sources:**
  - GDPR Recital 23. EUR-Lex: https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32016R0679 (primary).
  - EDPB Guidelines 3/2018 (text via gdpr-text.com): https://gdpr-text.com/de/guidelines/territorialscope/
  - ICO, UK representatives (offers to people in the UK): https://cy.ico.org.uk/for-organisations/data-protection-and-the-eu/data-protection-and-the-eu-in-detail/the-uk-gdpr/uk-representatives (primary).

### 3b. EU representative (Art 27) and UK representative
- [ ] **Rule.** A non-EU controller caught by Art 3(2) must appoint, in writing, a representative in the EU. The same applies in the UK. The exemption, Art 27(2)(a), applies only if all three are true:
  1. the processing is *occasional*;
  2. it involves no large-scale special-category or criminal data;
  3. it is unlikely to result in a risk to people.

  Our processing is low-risk (name, email, payment reference, no special-category data). The risk is condition 1: steady online sales may not count as "occasional", and I could not read the EDPB's narrow reading of that word on a primary page (**unverified**).
- [ ] **What to do:**
  - Decide and record the position in an internal note: either "exemption relied on: low-risk, minimal data", or appoint representatives.
  - EU and UK representative services typically cost money. That conflicts with the "free only" rule, so this is a decision for the owner.
  - If you rely on the exemption, minimise data: no accounts unless needed, and no tracking cookies.
- **Sources:**
  - UK GDPR Art 27. legislation.gov.uk (latest amendment 30 Sep 2026): https://www.legislation.gov.uk/eur/2016/679/article/27/data.html (primary).
  - ICO, UK representatives: https://cy.ico.org.uk/for-organisations/data-protection-and-the-eu/data-protection-and-the-eu-in-detail/the-uk-gdpr/uk-representatives (primary).
  - EU text, Art 27 (copy): https://gdpr-info.eu/art-27-gdpr/

### 3c. What the privacy notice must contain (Art 13)
- [ ] Include every item below.
  1. Identity and contact details: the seller's name and email, with no street address shown. Note that Art 13 asks for "contact details", and an email alone is commonly accepted.
  2. Representative's details, if one is appointed.
  3. DPO, if any. None is needed here.
  4. Purposes of the processing: order fulfilment, licence checks, support, fraud prevention, legal and tax records.
  5. Lawful basis for each purpose: contract (Art 6(1)(b)), legal obligation (6(1)(c)), legitimate interests (6(1)(f)).
  6. Which legitimate interests are relied on.
  7. Recipients: Razorpay, PayPal, the hosting provider, the email provider, Google (Chrome Web Store).
  8. International transfers (see below).
  9. Retention: for example, invoices for the period Indian tax law requires.
  10. Rights: access, rectification, erasure, restriction, portability, and objection. The right to object must be shown separately.
  11. The right to withdraw consent.
  12. The right to complain to a supervisory authority: the ICO or the buyer's EU authority.
  13. Whether giving the data is a contractual requirement.
  14. Any automated decision-making. There is none here.

  **Transfers wording:** "We are based in India. When you buy from us, your data is transferred to and processed in India and by our payment and hosting providers in other countries. The transfer is necessary to perform our contract with you (GDPR / UK GDPR Art 49(1)(b)). Where a provider offers Standard Contractual Clauses or an adequacy-based transfer, we rely on those (Art 46). You can ask us for a copy of the relevant safeguards."

  Whether Art 49(1)(b) may be relied on for *systematic* transfers is debated. The EDPB reads derogations narrowly. **Unverified** on a primary page in this research.
- **Sources:**
  - ICO, "What privacy information should we provide?" (the full list; page under review for the DUA Act 2025): https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/individual-rights/the-right-to-be-informed/what-privacy-information-should-we-provide (primary).
  - GDPR Art 13 (EUR-Lex, primary): https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32016R0679. The article text was not reachable in my fetch window, so the list above follows the ICO, which mirrors Art 13.

---

## 4. United States

### 4a. Privacy laws
- [ ] **CCPA/CPRA.** For a for-profit doing business in California, the gross-revenue threshold is **$26,625,000** for 1 Jan 2025 to 31 Dec 2026. It becomes **$28,488,750 from 1 Jan 2027** (CPPA page posted 8 Dec 2026). The other two triggers (100,000+ consumers' data bought, sold or shared, or 50%+ of revenue from selling or sharing) were **not re-verified** on this page. A tiny seller that does not sell or share data meets none of the three.
- [ ] **GPC.** Under 11 CCR §7025, a CCPA-covered business that sells or shares personal information *must* treat an opt-out preference signal such as GPC as a valid opt-out. The CPPA and the CA, CO and CT Attorneys General ran a GPC sweep in Sep 2025. We are not covered, but honouring GPC is cheap: if you use any ad or analytics pixel, switch it off when the browser sends `Sec-GPC: 1`. That keeps us safe if we grow.
- [ ] **Other states.** The IAPP counts 19 states with comprehensive laws (page updated 27 Oct 2025). Most apply only above a number of consumers.
  - Connecticut drops to 35,000 consumers from July 2026, and Montana to 25,000, per Troutman.
  - A tiny seller with a few hundred buyers per state will not meet these.
  - **Exception: Texas (and Nebraska) have no numeric threshold.** They exempt SBA-defined small businesses. Even small businesses need *consent before selling sensitive data* (Texas AG). We sell no data, so we are fine.
- **Sources:**
  - CPPA, "Updated Monetary Thresholds in CCPA" (page: 8 Dec 2026): https://www.cppa.ca.gov/regulations/cpi_adjustment.html (primary).
  - 11 CCR §7025 (Cornell LII): https://law.cornell.edu/regulations/california/11-CCR-7025
  - CPPA announcement on the GPC sweep (9 Sep 2025): https://cppa.ca.gov/announcements/2025/20250909.html (primary).
  - Texas AG, TDPSA: https://www.texasattorneygeneral.gov/consumer-protection/file-consumer-complaint/consumer-privacy-rights/texas-data-privacy-and-security-act (primary).
  - IAPP overview: https://iapp.org/resources/article/us-state-privacy-laws-overview
  - Troutman (page: 24 Sep 2025, modified 25 Jun 2026): https://www.troutmanprivacy.com/2025/09/2025-state-privacy-guide-us-state-consumer-data-privacy-laws-applicability/

### 4b. US sales tax on digital goods
- [ ] **Rule.** After *Wayfair*, a remote seller must collect a state's sales tax only once it crosses that state's economic-nexus threshold.
  - The common threshold is $100,000 of sales into the state. Washington, for example, counts gross receipts over $100,000 in the current or prior year.
  - California's threshold is $500,000.
  - 16+ states, including CA, WA and IL, have *dropped* the 200-transaction test.
  - Whether a digital good is taxable at all varies by state. California taxes electronically transferred digital products **from 1 Jan 2027**, but excludes e-books.
  - The state pages I read speak of "out-of-state" sellers and do not address foreign sellers explicitly (**unverified**).
  - At our volumes, a few thousand dollars spread across states, **no collection obligation arises**.
- [ ] **What to do:**
  - Track US sales per state in a sheet. Review if any one state nears $100k.
  - Selling through a merchant of record (see 5c) removes this question entirely.
- **Sources:**
  - Washington DOR, remote sellers: https://dor.wa.gov/taxes-rates/retail-sales-tax/marketplace-fairness-leveling-playing-field/remote-sellers (primary).
  - CDTFA, Wayfair general information ($500,000): https://www.cdtfa.ca.gov/industry/wayfair/general-information.htm (primary).
  - CDTFA, digital products from 1 Jan 2027: https://cdtfa.ca.gov/industry/retailers-and-purchasers-of-digital-products/retailers.htm (primary).
  - Avalara (page: 3 Aug 2026, modified 15 Dec 2026): https://www.avalara.com/us/en/blog/2025/06/states-eliminating-economic-nexus-transaction-thresholds

---

## 5. VAT and GST on business-to-consumer (B2C) digital sales outside India

### 5a. EU
- [ ] **Rule.** A business *not established in the EU* owes EU VAT at the buyer's country rate **from the first euro**. The €10,000 threshold is only for suppliers established in a single member state. Ireland's Revenue says it does not apply to "supplies of TBE services made by a supplier who is not established in the European Union".
  - Registering in *one* member state under the **non-Union OSS** covers all EU B2C services. Returns are quarterly.
- [ ] **Are our products "electronically supplied services"?**
  - **Yes:** downloadable PDFs and e-books, software and extension licences, automated web-app unlocks, and automated online teaching material. These are covered by Implementing Reg 282/2011 Art 7 and Annex I.
  - **Probably no:** custom videos made by a person with significant human input. Art 7(1) requires "minimal human intervention". For a non-EU supplier those may fall under the general B2C rule, which would mean no EU VAT. This is **unverified**: confirm with a tax adviser.
- [ ] **What to do:** either (a) register for non-Union OSS, for example in Ireland, and charge EU VAT at checkout by buyer country, or (b) sell to EU buyers only through a merchant of record. Option (b) is the practical choice for a one-person company.
- **Sources:**
  - EC OSS portal (non-Union scheme): https://vat-one-stop-shop.ec.europa.eu/one-stop-shop_en (primary).
  - Irish Revenue, electronically supplied services (page: 6 Jul 2026): https://www.revenue.ie/en/vat/vat-on-services/electronic-services/vat-and-electronically-supplied-services/index.aspx (primary).
  - Irish Revenue, non-Union scheme (page: 19 Jun 2026): https://www.revenue.ie/en/vat/vat-ecommerce/non-union-scheme/index.aspx
  - Implementing Reg 282/2011, Art 7 and Annex I (consolidated 1 Jan 2020): https://eur-lex.europa.eu/eli/reg_impl/2011/282/2020-01-01/eng (primary).

### 5b. UK and other countries
- [ ] **UK.** A non-established taxable person must register "if you make taxable supplies of any value in the UK". **There is no threshold.**
  - Digital services include e-books and "other digitised documents such as PDFs" that are delivered automatically.
  - Notice 700/1 was updated 5 Aug 2026. VATREG37210 was updated 8 Dec 2026.
  - Sources:
    - https://www.gov.uk/government/publications/vat-notice-7001-should-i-be-registered-for-vat/vat-notice-7001-should-i-be-registered-for-vat
    - https://www.gov.uk/guidance/the-vat-rules-if-you-supply-digital-services-to-private-consumers
    - https://gov.uk/hmrc-internal-manuals/vat-registration-manual/vatreg37210 (all primary).

| Country | Threshold for foreign B2C digital sellers | Primary source (page date) | Second source |
|---|---|---|---|
| Australia | A$75,000 GST turnover connected with Australia; simplified registration available | ATO, GST for non-residents (updated 11 Sep 2025): https://ato.gov.au/businesses-and-organisations/international-tax-for-business/foreign-residents-doing-business-in-australia/gst-for-non-residents | Same figure in ATO "Non-resident businesses and GST" search listing (not separately fetched: **2nd source unverified**) |
| New Zealand | NZ$60,000 in the last or next 12 months | IRD, remote services (updated 12 Sep 2026): https://www.ird.govt.nz/en/gst/gst-for-overseas-businesses/supplying-remote-services-into-new-zealand | **2nd source not fetched** |
| Norway | NOK 50,000 in 12 months; VOEC simplified scheme from the first sale | Altinn, VAT for foreign companies (updated 17 Mar 2026): https://info.altinn.no/en/start-and-run-business/direct-and-indirect-taxes/indirect-taxes/vat-specific-information-for-foreign-companies/ | **2nd source not fetched** |
| Switzerland | CHF 100,000 *worldwide* turnover, then liable for any Swiss supply; Swiss tax representative needed | ESTV, foreign companies: https://www.estv.admin.ch/en/vat-liability-foreign-companies | Avalara, Swiss e-services (CHF 100,000): https://www.avalara.com/vatlive/en/country-guides/europe/switzerland/swiss-vat-electronic-services.html |
| Singapore | Global turnover > S$1m AND B2C remote services to SG > S$100,000 | IRAS, OVR: https://www.iras.gov.sg/taxes/goods-services-tax-(gst)/gst-registration-deregistration/check-if-you-need-to-register-for-gst-(ovr) | **2nd source not fetched** |
| Japan | Taxable B2C sales in the base period > ¥10m; a Japanese tax agent is needed; platform operators above ¥5bn are treated as the supplier | NTA leaflet (2015, rev. 2016, **may be out of date**): https://www.nta.go.jp/english/taxes/consumption_tax/cross-kokugai-en.pdf | Avalara (page: 31 Aug 2026): https://www.avalara.com/vatlive/en/country-guides/asia/japan/japanese-consumption-tax-electronic-services.html |
| Canada | Simplified GST/HST registration once supplies to Canadian recipients exceed CA$30,000 (the 12-month window was not confirmed on the page read) | CRA (modified 8 Dec 2026): https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/gst-hst-businesses/digital-economy-gsthst/register-get-ready.html | **2nd source not fetched** |

*The "2nd source not fetched" rows rest on one primary page each. Treat them as single-sourced.* Several other countries tax foreign digital sellers from the first sale. That list was **not researched**.

### 5c. Merchant-of-record (MoR) platforms
- [ ] **Rule.** An MoR is the legal seller to the consumer. It collects and remits VAT, GST and sales tax, and handles chargebacks. You then sell to the MoR, which is a B2B export of services from India. This is the simplest way to deal with 5a, 5b and 4b.

| Platform | Fee (from its own pricing page, read 22 Dec 2026) | Tax handling | Second source |
|---|---|---|---|
| Paddle | 5% + 50¢ per checkout transaction; custom pricing for products under $10 | MoR: collects, files and pays sales tax and VAT | https://paddle.com/pricing ; Dodo's comparison blog says 5% + 50c: https://dodopayments.com/blogs/paddle-fees-explained |
| Lemon Squeezy | 5% + 50¢; +1.5% outside the US, +1.5% PayPal, +0.5% subscriptions; non-US payout 1% (Stripe) or 3% capped at $30 (PayPal). **Closed to new sign-ups; shuts down 31 Mar 2027** (now Stripe "Managed Payments") | MoR for all jurisdictions | https://lemonsqueezy.com/pricing ; https://docs.lemonsqueezy.com/help/getting-started/fees |
| Gumroad | Direct sales 10% + $0.50 (5% + $0.50 after $20k a month); Discover 30%; card and PayPal processing extra | Collects and remits VAT in EU and UK on digital goods, GST in AU and SG, some US states (Discover) and Canada (Discover only); **not elsewhere**; Indian sellers remit their own GST | https://gumroad.com/help/article/66-gumroads-fees.html ; https://gumroad.com/help/sales-tax |
| Dodo Payments | 4% + $0.40 base; +1.5% non-US cards; +0.5% subscriptions; +3% PayPal; India domestic 4% + $0.15; $1 per refund; $30 per dispute; $5 on payouts under $1,000 (the page conflicts on this) | MoR, "global tax compliance (VAT, GST, sales tax)" | https://dodopayments.com/pricing ; Checkout Page blog (page: 20 Nov 2026): https://checkoutpage.com/blog/dodo-payments-pricing |

**Note for the owner:** Dodo was "parked" earlier. On tax grounds alone, an MoR fee of about 5–7% is likely cheaper than registering for OSS, UK, NO, CH and others yourself. That is a judgment, not data. Paddle has the most established MoR position; Lemon Squeezy is closing.

---

## 6. India side

### 6a. GST
- [ ] **Exports count toward aggregate turnover.** The definition covers "exports of goods or services or both". Registration is needed only above **₹20 lakh** (₹10 lakh in special-category states; Telangana is not one).
- [ ] **Interstate services, including exports, need no registration below the threshold.** An export of services is an inter-State supply. Notification 10/2017-Integrated Tax exempts persons making inter-State supplies of taxable services with all-India aggregate turnover up to ₹20 lakh from registering. I read it on gstzen, not on cbic.gov.in, so this is **primary not read**.
- [ ] **A Letter of Undertaking (LUT) is only for registered persons.** Rule 96A covers "any registered person availing the option to supply... for export without payment of integrated tax". An unregistered supplier has nothing to file.
  - If you register later (by crossing ₹20 lakh), file the LUT (RFD-11) before exporting.
  - Payment for services must be received within one year of the invoice, or the FEMA period, whichever is later. Otherwise IGST becomes payable.
- [ ] **Domestic Indian sales count too.** Indian buyers paying through Razorpay are not exports, but they still add to the same ₹20 lakh total.
- **Sources:**
  - CBEC/CBIC flyer "Aggregate turnover in GST": https://cbic-gst.gov.in/hindi/pdf/e-version-gst-fliers/aggregate-turnover-in-GST_04aug2017.pdf (primary).
  - GST Council copy of the same: https://gstcouncil.gov.in/sites/default/files/e-version-gst-flyers/Aggregate%20Turnover..pdf (primary).
  - CBIC tax repository, Rule 96A (amended to Notfn 12/2024-CT): https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter10/rule96a_v1.00.html (primary).
  - Notfn 10/2017-IT via gstzen: https://gstzen.in/a/integrated-tax-notification-102017-seeks-to-exempt-persons-making-inter-state-supplies-of-taxable-services-from-registration-under-section-232.html

### 6b. RBI / FEMA
- [ ] **Realisation period.** Export proceeds must be realised and repatriated within **9 months**.
  - The RBI Master Direction says nine months "until further notice" (last update listed 17 Jul 2026).
  - Taxmann reports the FEMA (Export of Goods and Services) Regulations 2026: 9 months, or 12 months if invoiced or settled in INR (effective 2026).
  - Taxmann flags its own citation as inconsistent. **Check the RBI notification before relying on the 12-month figure.**
  - PayPal and Razorpay settle within days, so this rarely matters.
- [ ] **Cross-border payment aggregators (PA-CB).** The RBI Master Direction on Payment Aggregators (updated 11 Nov 2026) caps PA-CB transactions at ₹25 lakh each. The PA-CB must give exporters' AD banks the documents needed to close their EDPMS entries.
- [ ] **Purpose code and FIRA:**
  - **PayPal India:** a purpose code is required before funds can be withdrawn. P0802 (software) is PayPal's own example. For PDFs, study kits and videos, choose the closest code with your bank; the exact code is **unverified**.
  - PayPal gives a **free weekly Digital FIRA** from Feb 2026, under Reports > Tax. A custom FIRA through Citibank costs ₹100 per transaction plus GST.
  - **Razorpay:** set the purpose code under Account & Settings > International Payment Codes, or FIRS certificates are not generated. Download FIRS monthly from the dashboard.
- **Sources:**
  - RBI Master Direction, Export of Goods and Services: https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=10395 (primary).
  - Taxmann (page: 8 Jun 2026, updated 14 Dec 2026): https://www.taxmann.com/post/blog/rbi-restores-export-proceeds-realisation-period-to-9-months
  - RBI MD on Payment Aggregators: https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=12896 (primary).
  - PayPal purpose code: https://www.paypal.com/in/cshelp/article/HELP978 (primary).
  - PayPal FIRC/FIRA: https://www.paypal.com/in/business/firc-certificate (primary).
  - Razorpay FIRS: https://razorpay.com/docs/payments/international-payments/firs-automated-process.md (primary).

### 6c. PayPal India account rules
- [ ] **Rules:**
  - Indian PayPal accounts **cannot receive domestic (Indian) payments**. They can receive international payments in **25+ currencies**.
  - Balances are **swept to the Indian bank account daily**. Manual withdrawal is not available, and funds take up to 5 business days to arrive.
  - The fee for receiving international commercial payments is **4.40% plus a fixed fee by currency** (for example $0.30 or €0.35). Conversion to INR adds **3.0% above the base rate**. That page's last update is 28 Mar 2024, so recheck it in the dashboard.
- [ ] **What to do:**
  - Offer PayPal to non-Indian buyers only, and Razorpay to Indian buyers.
  - Set the purpose code once.
  - Download the weekly FIRA for your records.
- **Sources (all PayPal's own pages, primary; the fee page is from PayPal's archive site):**
  - https://paypal.com/in/cshelp/article/can-i-use-paypal-to-receive-payments-from-indian-customers-help1049
  - https://paypal.com/in/cshelp/article/HELP394
  - https://history.paypal.com/in/webapps/mpp/merchant-fees
  - Wise (page: 30 Jun 2026, same 4.40% and 3.0%): https://wise.com/in/blog/how-to-use-paypal-india

### 6d. Razorpay international cards
- [ ] **Rules:**
  - Activate under **Account & Settings > International payments > Activate** (International Cards).
  - Documents: PAN, Udyam certificate, business address proof, authorised signatory, video KYC.
  - You can charge in **160+ currencies** by passing `currency: "USD"` with the amount in subunits (cents). Settlement is always in **INR**, at the rate when the payment was created, typically T+7.
  - Payments fail if the customer's email or phone is a dummy value.
  - Fee: **3% + GST** on international cards, against 2% + GST for domestic. Optional chargeback protection adds 1%.
  - Refunds go back in the original currency.
- **Sources:**
  - Razorpay docs, International payments: https://razorpay.com/docs/payments/international-payments.md (primary).
  - Razorpay FAQ (INR settlement, T+7): https://razorpay.com/docs/payments/international-payments/faqs.md (primary).
  - Razorpay international cards page ("3%*"): https://razorpay.com/accept-international-payments/cards/ (primary).
  - Razorpay pricing blog (page: 13 Feb 2026, updated 16 Dec 2026): https://razorpay.com/blog/razorpay-payment-gateway-pricing-explained/

---

## 7. Chrome Web Store
- [ ] **Regions.** The Distribution tab offers "All regions" or a chosen list of countries, and you can untick countries to exclude them. Visibility can be Public, Unlisted or Private.
  - Source: https://developer.chrome.com/docs/webstore/cws-dashboard-distribution (updated 7 Dec 2020, primary).
  - Source: https://developer.chrome.com/docs/webstore/cws-dashboard-listing (primary).
- [ ] **Localisation:**
  - Put strings in `_locales/<code>/messages.json`. Declare `"default_locale"` in the manifest; it is required once `_locales` exists.
  - Use `__MSG_name__` in the manifest and CSS, and `chrome.i18n.getMessage()` in JavaScript.
  - The default locale must contain every string.
  - In the Store listing tab, a language dropdown lets you add a description, screenshots and a promo video for each locale. Each locale corresponds to one `_locales` folder. Promo tiles cannot be localised.
  - Sources: https://developer.chrome.com/docs/extensions/reference/api/i18n and https://developer.chrome.com/webstore/i18n (updated 1 Dec 2026), plus the listing page above (all primary).
- [ ] **Payments.** Chrome Web Store payments are **discontinued**. No new paid items since 21 Sep 2020, and no charging at all since 1 Feb 2021. Developers must use their own payment processor and their own licence tracking.
  - This means Razorpay, PayPal or an MoR plus our own licence server. The listing must disclose paid features. That policy page was not fetched (**unverified**).
  - Sources: https://developer.chrome.com/webstore/cws-payments-deprecation (primary); 9to5Google (22 Sep 2020): https://9to5google.com/2020/09/22/google-chrome-paid-extensions-deprecation/ (listed in search; not separately fetched).

---

## 8. Chargebacks, refunds and PayPal Seller Protection
- [ ] **Rule.** PayPal Seller Protection (India page, updated 26 Jan 2026) *can* cover intangible and digital items, but only in two cases:
  - for **Unauthorized Transaction** claims;
  - where PayPal marked the transaction eligible.

  You must provide "compelling evidence" of delivery, such as a system record showing the send date and the electronic delivery to the buyer's email or IP, or that the buyer accessed or downloaded it.
  - **Significantly Not as Described** claims are never covered.
  - Item Not Received claims filed directly with the card issuer are not covered.
  - The US page has the same rules and also requires a US account address.
- [ ] **What to do:**
  - Log for every order: delivery email sent (timestamp, message-id), download or licence activation (timestamp, IP), and the checkout consent from 1a.
  - Keep product descriptions accurate. SNAD is not protected, so a fair description is the only defence.
  - Answer disputes within PayPal's deadline.
- [ ] **Refund and chargeback wording (good practice):**
  - "If something is wrong with your purchase, email us first at the support address. We reply within 2 business days and will fix it or refund you."
  - "EU/UK buyers: see your 14-day withdrawal rights above. Digital downloads delivered with your consent are non-refundable unless faulty or not as described."
  - "Subscriptions: cancel anytime from your account. A cancellation in the first 14 days is refunded pro-rata."
  - Never imply that statutory rights are excluded. In the UK and EU, rights for faulty digital content always remain.
- **Sources:**
  - PayPal India Seller Protection: https://www.paypal.com/in/webapps/mpp/ua/seller-protection (primary).
  - PayPal US Seller Protection (updated 26 Jan 2026): https://www.paypal.com/us/webapps/mpp/ua/seller-protection (primary).
  - Razorpay chargeback protection (+1%): https://razorpay.com/blog/razorpay-payment-gateway-pricing-explained/

---

## Could not verify on a primary page
- EDPB's narrow reading of "occasional" (Art 27(2)), and whether Art 49(1)(b) may support systematic transfers.
- The CJEU *VKI v Amazon* text (curia.europa.eu not fetched), and Brussels I bis consumer jurisdiction.
- Notification 10/2017-IT on cbic.gov.in (read on gstzen only), and the exact RBI purpose code for e-books and videos.
- Whether US states' economic nexus expressly covers foreign sellers, and whether the UK subscription regime expressly reaches non-UK traders.
- Whether custom videos are "electronically supplied services" (EU) or "digital services" (UK).
- The application date of Dir 2023/2673 on EUR-Lex (confirmed via ECC-Net and iubenda instead).
- Second sources for the AU, NZ, NO, SG and CA thresholds, and current Japan rules beyond Avalara (the NTA leaflet is from 2016).
