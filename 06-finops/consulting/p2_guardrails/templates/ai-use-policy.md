# AI Usage Policy: {{company.legal_name}}

**[LAWYER CHECK]** Check with a lawyer before giving this to a client. This is Kalpa Labs' starting draft in plain English, not legal advice and not a certification. `build_pack.py` fills the `{{...}}` blanks from the client's answers; anything still in `{{...}}` must be filled or deleted, and every point marked [LAWYER CHECK] must be read by the client's lawyer before staff sign it.

| Field | Value |
|---|---|
| Version | {{policy.version}} |
| Owner (named person) | {{policy.owner_name}}, {{policy.owner_role}} |
| Approved by (top management) | {{policy.approver_name}} on {{policy.effective_date}} |
| Next review | {{policy.review_date}} (at most 12 months away), or sooner after a big change in our AI use or the law |
| Linked documents | Privacy notice, model register, information security policy, HR conduct rules |

## 1. Why we have this policy
We use AI to {{policy.purpose}}. We want AI to be useful, safe, fair, private and honest with the people it affects. This policy says what is allowed, what is not, and who decides.

It follows the seven principles of India's AI Governance Guidelines (MeitY, 5 November 2025): trust, people first, innovation over restraint, fairness and equity, accountability, understandable by design, and safety, resilience and sustainability. Those guidelines are voluntary; the laws listed in section 8 are not. [LAWYER CHECK]

## 2. Who and what it covers
- All staff, contractors and interns of {{company.brand_name}}.
- Every AI system we build, buy or use for work, as listed in the **model register** (`model-register.csv`). A tool that is not on the register may not be used for work.

## 3. Rules for everyone
1. **Approved tools only.** Use AI tools on the model register. To add one, ask {{policy.owner_name}}.
2. **Keep personal and secret data out of unapproved tools.** Never paste customer personal data, passwords, API keys, confidential code, contracts or financials into an AI tool that the register does not approve for that kind of data. [LAWYER CHECK]
3. **A person checks before it counts.** AI output that goes to a customer, decides something about a person, or is published is checked by a person first.
4. **Say when it is AI.** People chatting with our bot are told at the start that it is an AI, in the language they use. AI-made images, audio and video that look real are labelled as AI-made. [LAWYER CHECK]
5. **Banned uses:** {{policy.banned_uses}} [LAWYER CHECK]
6. **Report problems the same day** to {{policy.incident_channel}}: wrong, harmful, biased or leaked output, or a strange request to an AI system. Nobody is punished for reporting in good faith.

## 4. Rules for teams that build AI features
1. Add the system to the model register before launch, with a named owner and its risk level.
2. Test for prompt injection and data leaks before launch and after every model or prompt change, and keep the results.
3. Remove or mask personal data before it reaches a model where you can. Keep access logs for {{policy.log_retention_days}} days and limit who can read them. The DPDP Rules ask for at least one year of logs for personal data processing. [LAWYER CHECK]
4. Use an AI provider only under signed terms that cover how it uses our data, where it stores it and when it deletes it. Record the provider and region in the register. [LAWYER CHECK]
5. Watch cost, errors and misuse after launch, and name one person who acts on alerts.

## 5. Roles
| Role | Person | Does what |
|---|---|---|
| AI policy owner | {{policy.owner_name}} | Keeps this policy and the model register current |
| Approver | {{policy.approver_name}} | Signs off new AI systems and high risks |
| Privacy and grievance contact | {{company.grievance_name}} | Data questions, user rights requests, complaints, breaches [LAWYER CHECK] |
| System owner | named per system in the register | Testing, monitoring and incidents for that system |

## 6. Incidents
An AI incident is harmful, wrong, leaked or unlawful AI output, or an attack on an AI system. Steps: stop or limit the system, tell {{policy.owner_name}}, record it, fix the cause, and tell the people affected and the authorities where the law requires. For a personal data breach, the DPDP Rules ask us to tell each affected person and the Data Protection Board without delay, then send the Board a detailed report within 72 hours, once those rules apply (13 May 2027). Cyber incidents may also need a report to CERT-In. [LAWYER CHECK]

## 7. Breaking the policy
Breaking this policy may lead to {{policy.consequences}}. [LAWYER CHECK]

## 8. Laws and guidance this policy keeps in mind
- Digital Personal Data Protection Act, 2023 and DPDP Rules, 2025 (most duties from 13 May 2027). Until then the IT Act, 2000 section 43A and its 2011 SPDI Rules apply. [LAWYER CHECK]
- Information Technology Amendment Rules, 2026 on AI-made ("synthetically generated") audio, images and video, in force from 20 February 2026. Plain text is outside that definition; whether the rules reach our product is a question for our lawyer. [LAWYER CHECK]
- India AI Governance Guidelines (MeitY, November 2025): voluntary.
- EU AI Act Article 50 transparency duties, only if we serve people in the EU. EU users: {{company.eu_users}}. [LAWYER CHECK]

## 9. Sign-off
Approved by: ____________________  Date: __________

---
Template by Kalpa Labs (AI FinOps + AI Guardrails consulting). Not a certification, not legal advice.
