# Offer: AI policy document pack, fixed price (b6, Ledger Peaks consulting)

_Draft by Claude, 10 Dec 2026. Status: **internal draft, nothing published or sent. Price ₹4,999 approved by Akhil on 11 Dec 2026 (C132).** Everything marked **[AKHIL YES]** waits on his decision; everything marked **[LAWYER CHECK]** waits on a lawyer's read before a client sees it._

## 1. The offer in one paragraph (client-facing wording)
**Your AI paperwork, filled in for your company, in 3 working days.** You answer one short form. We hand back three working drafts filled in with your facts: an AI usage policy for your staff, a privacy-notice draft that follows the items listed in DPDP Rule 3, and a model register that lists every AI tool you use, its provider, data and owner. These are templates filled with your facts, not legal advice and not legal drafting: Kalpa Labs is not a law firm. Your own advocate reviews and finalises them before anyone signs or publishes them. It is a fixed price, not hours.

What we never say: "compliant", "certified", "lawyer-drafted" or "legal advice". The documents are drafts for the client's lawyer. Kalpa Labs is not a law firm and not a certification body.

## 2. What is inside
| Document | Built from | What it covers |
|---|---|---|
| AI usage policy | `p2_guardrails/templates/ai-use-policy.md` | Approved tools, data rules, human review, AI disclosure, banned uses, roles, incidents (72-hour Board report once DPDP Rules apply), the laws it keeps in mind |
| DPDP privacy notice | `p2_guardrails/templates/dpdp-privacy-notice.md` | The Rule 3 items (itemised data, purpose for each, services, how to withdraw consent, exercise rights and complain to the Board), plus AI use, processors, storage region, retention, children |
| Model register | `p2_guardrails/templates/ai-system-inventory.csv` | One row per AI system: owner, provider, model, region, data types, personal data, children, human review, disclosure, logs, risk |
| Read-me-first | made by `build_pack.py` | The points for their lawyer, notes before publishing, and anything still open |

How it is made: the client's answers go into one JSON file (shape: `p2_guardrails/pack_example_SYNTHETIC.json`), then
```bash
cd 06-finops/consulting && python3 p2_guardrails/build_pack.py answers.json --out pack/
```
The builder refuses to finish if a blank is left, if the rights reply time is over 90 days (Rule 14(3)), if logs are kept under one year (Rule 8(3)), if a data item has no purpose (Rule 3), if English is missing, if the policy review is more than 12 months away, if an answer is empty, of the wrong type or contains template braces, or if an AI system has no owner. Our own footer and template notes are stripped from the client's copy. Tests: `tests/test_build_pack.py`.

## 3. Where it sits in our ladder
Below the approved **P2 AI Guardrails Setup** (₹39,999, C61), which adds the risk register, prompt-injection and data-leak tests and the DPDP + Art. 50 checklist. The pack is the paperwork part of P2 only, for teams that want the documents first. A client who later buys P2 can be given the pack price off P2. **[AKHIL YES]**

## 4. Prices people pay today (checked 10 Dec 2026)
| Source | Price | What you get | Link |
|---|---|---|---|
| EzyLegal | ₹499 | Do-it-yourself privacy policy from a questionnaire | https://www.ezylegal.in/privacy-policy/pricing |
| GRC Solutions (UK) | £30 first year | AI policy template only, you fill it | https://uk.grcsolutions.io/product/artificial-intelligence-ai-policy-template |
| LegalKart | ₹3,999 | One privacy policy drafted by a lawyer, 60 min talk time | https://www.legalkart.com/document-drafting/startup-documents/privacy-policy |
| EzyLegal | ₹3,999 | One privacy policy customised with a lawyer, 2 iterations | https://www.ezylegal.in/privacy-policy/pricing |
| Stratgik | ₹14,999 + GST | DPDP readiness audit (gap report, 90-day plan) | https://stratgik.com/dpdp-compliance |
| Stratgik | ₹49,999 + GST | Full DPDP setup incl. notice in English + Hindi, consent banner, breach playbook | https://stratgik.com/dpdp-compliance |
| dcomply | ₹49,999 | Pre-seed DPDP readiness | https://dcomply.in/dpdp-for-startups |

Read: a single lawyer-drafted privacy policy costs about ₹4,000; full DPDP programmes start near ₹50,000. Nobody in this list sells an AI-specific pack (AI policy + DPDP notice + model register) filled in for the company. Our pack is not lawyer-drafted, so the client still pays for their own lawyer's read.

**Price: ₹4,999 one-time, + GST only if Kalpa Labs is registered (Akhil chose option 2 on 11 Dec 2026).** The options he was shown:
1. **₹2,999.** Below one lawyer-drafted policy. Easiest yes; thin for 3 documents.
2. **₹4,999 (chosen).** Same as the audit, so the ladder stays simple: ₹4,999 audit or pack, ₹39,999 P2. Close to one lawyer-drafted policy while giving three AI-specific documents.
3. **₹7,999.** Leaves the most room below P2, but costs twice a lawyer-drafted policy for documents that still need a lawyer.

## 5. Delivery (about 1 hour of Akhil's time per client)
1. Client fills the questionnaire (we turn it into `answers.json`). No logins, no personal data of their users.
2. `build_pack.py` makes the pack; Akhil reads it (30 min).
3. 30-minute call to walk through it; one round of changes.
4. Hand over by email from the business Gmail. Delete the answers file 14 days later unless they buy more.

## 6. What needs a lawyer before the first sale
Kalpa's own lawyer reads the **templates once** (not each client's pack), CEO queue C133:
- The 22 points marked [LAWYER CHECK] in the templates: 13 in `ai-use-policy.md`, 9 in `dpdp-privacy-notice.md` (2 of those are publishing notes that go into the client's read-me-first file).
- Whether the notice should keep the SPDI Rules 2011 note until 13 May 2027.
- Whether a client's own text-only chatbot is an "intermediary" under the IT Amendment Rules 2026 (Nishith Desai's note says plain text is outside the synthetic-media definition, but the intermediary point is open).
- The short client terms for the pack: "draft for your lawyer, not legal advice", liability limited to the fee, data deleted in 14 days.

The client's own lawyer still reads their filled pack; the read-me-first file says so.

## 7. Law and dates the templates rely on (checked 10 Dec 2026, three sources each)
- **DPDP Rules 2025**: notified 13 Nov 2025; Rule 4 from 13 Nov 2026; Rules 3, 5–16, 22, 23 and the penalties from 13 May 2027 (consentos.in status page 8 Dec 2026; Hogan Lovells; India Briefing). MeitY's January 2026 idea of a 12-month window for Significant Data Fiduciaries is still a proposal, not notified (consentos.in; dpdprules.org; Business Standard 22 Jan 2026).
- **72-hour detailed report to the Board** (Hogan Lovells; India Briefing; repo source Baker Botts). **Logs kept at least one year** (Hogan Lovells; SCC Online; India Briefing). **48 hours' notice before erasure** (SCC Online; India Briefing). **90 days for rights requests** (PIB backgrounder; PandaONE on Rule 14(3)).
- **India AI Governance Guidelines** (MeitY, 5 Nov 2025): voluntary; seven sutras (PIB; JSA Prism Nov 2025; Legal500).
- **IT Amendment Rules 2026** (AI-made audio, images, video): notified 10 Feb 2026, in force 20 Feb 2026 (Bar & Bench; Nishith Desai; DSCI).
- **ISO/IEC 42005:2025** (AI impact assessment) published 28 May 2025 (iso.org). Not used in the pack; noted for P3.
